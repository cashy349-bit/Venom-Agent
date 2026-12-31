"""Structured model workflows. Drafts are data until the operator explicitly imports them."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from . import store as db
from .tools import extract, redact


def structured(text):
    text = re.sub(
        r"^~~~(?:json)?\s*|\s*~~~$",
        "",
        text.strip().replace(chr(96) * 3, "~~~"),
        flags=re.I,
    )
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object.")
    return obj


def field(d, k, limit=1500):
    v = d[k]
    if not isinstance(v, str) or not v.strip() or len(v) > limit:
        raise ValueError("Missing or invalid " + k)
    return v.strip()


def items(d, k, n=12):
    v = d[k]
    if (
        not isinstance(v, list)
        or not 1 <= len(v) <= n
        or not all(isinstance(x, dict) for x in v)
    ):
        raise ValueError("Expected a short non-empty list of " + k)
    return v


def blueprint(d, ctx):
    name = field(d, "goal", 200)
    tasks = items(d, "milestones")
    lines = [name]
    titles = []
    for i, t in enumerate(tasks, 1):
        title = field(t, "title", 175)
        titles.append(title)
        lines.append(
            f"{i}. {title}\nRequirement · "
            + field(t, "requirement")
            + "\nAcceptance test · "
            + field(t, "test")
            + "\nRisk · "
            + field(t, "risk")
        )
    return "\n\n".join(lines), dict(kind="board", tasks=titles)


def persona(d, ctx):
    name = field(d, "name", 48)
    instructions = field(d, "instructions", 3500)
    if name in db.roles(ctx.p):
        raise ValueError("Agent name already exists. Choose a new, unique name.")
    samples = items(d, "tests", 5)
    return name + "\n\n" + instructions + "\n\nTest cases\n" + "\n".join(
        "• " + field(t, "input") + " → " + field(t, "expected") for t in samples
    ), dict(kind="role", name=name, body=instructions)


def grounding(d, ctx):
    claims = items(d, "claims")
    sources = [extract(f) for f in ctx.files]
    lines = []
    count = 0
    for x in claims:
        text = field(x, "claim")
        q = field(x, "quote", 500)
        idx = next((n for n, doc in enumerate(sources) if q in doc), -1)
        if idx < 0:
            lines.append("Unverified quotation · " + text)
        else:
            count += 1
            line = sources[idx][: sources[idx].find(q)].count("\n") + 1
            lines.append(f"[{ctx.files[idx]['name']}:{line}] {text}\n“{q}”")
    return (
        f"{count}/{len(claims)} exact quotations located. This checks quotation presence, not the truth of the claim.\n\n"
        + "\n\n".join(lines)
        + "\n\nContradictions or gaps\n"
        + field(d, "gaps"),
        None,
    )


def learning(d, ctx):
    out = []
    for i, t in enumerate(items(d, "lessons"), 1):
        out.append(
            f"{i}. "
            + field(t, "topic")
            + "\nPractice · "
            + field(t, "exercise")
            + "\nReady when · "
            + field(t, "criterion")
        )
    return (
        "Prerequisites\n" + field(d, "prerequisites") + "\n\n" + "\n\n".join(out),
        None,
    )


def decisions(d, ctx):
    rows = []
    for x in items(d, "choices", 6):
        nums = [int(x[k]) for k in ("benefit", "effort", "risk")]
        if any(not 1 <= i <= 5 for i in nums):
            raise ValueError("Use 1–5 for all ratings.")
        score = nums[0] * 2 - nums[1] - nums[2]
        rows.append((score, field(x, "title"), nums, field(x, "tradeoff")))
    ranking = sorted(rows, reverse=True)
    result = "Model estimates · 2 × benefit − effort − risk. Values are subjective.\n\n"
    for score, name, nums, note in ranking:
        result += f"{name} · {score:+} points\nBenefit {nums[0]} · effort {nums[1]} · risk {nums[2]}\n{note}\n\n"
    return result + "Missing evidence\n" + field(d, "gaps"), None


RECIPES = {
    "Blueprint": (
        'Extract the goal, constraints and linked milestones in dependency order. Use {"goal":"...","milestones":[{"title":"...","requirement":"...","test":"...","risk":"..."}]}. Use at most 12 milestones. Keep each title under 175 characters.',
        blueprint,
    ),
    "Agent designer": (
        'Design a new specialized agent to fit this request. Use {"name":"unique name","instructions":"role, task and constraints","tests":[{"input":"...","expected":"..."}]} with two to five tests. Do not include system credentials or permissions.',
        persona,
    ),
    "Evidence": (
        'Extract claims using only the attached sources. Include short exact quotations preserving capitalization. Use {"claims":[{"claim":"...","quote":"..."}],"gaps":"conflicts, missing evidence and uncertainties"}. Include 1–12 claims.',
        grounding,
    ),
    "Curriculum": (
        'Design a learning sequence aligned to the goal. Use {"prerequisites":"...","lessons":[{"topic":"...","exercise":"...","criterion":"..."}]} with 1–12 lessons in order.',
        learning,
    ),
    "Decision": (
        'Compare 2–6 feasible alternatives using integer ratings from 1 to 5. Use {"choices":[{"title":"...","benefit":4,"effort":3,"risk":2,"tradeoff":"..."}],"gaps":"..."}. Include only reasoned estimates.',
        decisions,
    ),
}


def run(ctx, st, invoke, conversation, checkpoint, aliases):
    name = ctx.row["mode"]
    if name == "Evidence":
        ctx.first()
    role, convert = RECIPES[name]
    msgs = conversation(
        ctx, st, role + " Reply with one JSON object, without Markdown."
    )
    for i in range(2):
        for alias in aliases:
            try:
                answer = invoke(ctx, alias, msgs)
                break
            except RuntimeError:
                if alias == aliases[-1]:
                    raise
        try:
            result, draft = convert(structured(answer), ctx)
            if draft:
                st["draft"] = draft
                checkpoint(ctx, st)
            ctx.log("Validated", name + " · required fields checked")
            return result
        except (ValueError, KeyError, TypeError) as exc:
            if i:
                raise ValueError(
                    "The model did not follow the requested structure. Try a model with JSON support."
                ) from exc
            ctx.log("Correction", "Retrying a malformed structured answer.")
            msgs.append(
                {
                    "role": "user",
                    "content": "Return valid JSON. Fix this formatting error: "
                    + redact(str(exc))[:150],
                }
            )


def debate(ctx, st, invoke, conversation, checkpoint, names):
    if "arguments" not in st:

        def position(i):
            role = [
                "Propose the most practical approach to the request. State assumptions and risks.",
                "Independently propose a different feasible approach. Consider cost, reliability and tradeoffs.",
            ][i]
            return invoke(ctx, names[i % len(names)], conversation(ctx, st, role))

        with ThreadPoolExecutor(2) as pool:
            st["arguments"] = list(pool.map(position, [0, 1]))
        for text in st["arguments"]:
            ctx.log("Proposal", text)
        checkpoint(ctx, st)
    if "challenges" not in st:

        def critique(i):
            proposal = st["arguments"][1 - i]
            role = "Assess the other proposal for errors, unsupported claims and tradeoffs. Give specific changes."
            local = {"observations": ["Peer proposal:\n" + proposal[:4000]]}
            return invoke(ctx, names[i % len(names)], conversation(ctx, local, role))

        with ThreadPoolExecutor(2) as pool:
            st["challenges"] = list(pool.map(critique, [0, 1]))
        for text in st["challenges"]:
            ctx.log("Critique", text)
        checkpoint(ctx, st)
    st["observations"] = [s[:2600] for s in st["arguments"] + st["challenges"]]
    return invoke(
        ctx,
        names[0],
        conversation(
            ctx,
            st,
            "Use the two proposals and two peer critiques. Give the best supported conclusion, relevant disagreements and how to verify it.",
        ),
    )

# Optional connections

Keep operator credentials on the machine running the service. Use only tokens with the minimum necessary permissions. Venom Agent does not register cloud applications, create third-party accounts or refresh expiring access tokens. Replace expired tokens and restart the service. Do not include tokens in prompts, logs, screenshots or shared ZIPs.

| Tool | Configuration | Action |
| --- | --- | --- |
| /github owner/repository | GITHUB_TOKEN optional for public data | Read open issues or append /number for a specific issue |
| /papers keywords | Internet | Query Crossref metadata |
| /datasets keywords | Internet | Query the public Hugging Face dataset index |
| /connect gmail | GOOGLE_TOKEN | List Gmail labels |
| /connect calendar | GOOGLE_TOKEN | Read up to 25 upcoming primary calendar events |
| /connect drive | GOOGLE_TOKEN | Read metadata for up to 30 files |
| /connect onedrive | MS_TOKEN | Read root folder metadata |
| /connect outlook | MS_TOKEN | Read 20 message subjects and received times |
| /connect notion | NOTION_TOKEN | List users visible to the integration |
| /connect gitlab | GITLAB_TOKEN | Read recent project memberships |
| /connect home | HA_URL and HA_TOKEN | Read Home Assistant states |
| /telegram message | TELEGRAM_TOKEN and TELEGRAM_CHAT_ID | Request approval to send one message |
| /discord message | DISCORD_WEBHOOK | Request approval to post to a configured Discord channel |
| /mcp list | MCP_URL, optionally MCP_TOKEN | List tools exposed by a trusted Streamable HTTP server |
| /mcp tool-name {"key":"value"} | Add that name to comma-separated MCP_TOOLS | Review and invoke one tool |

WEB_HOSTS controls general public-page tools, including /fetch, /prices, /watch and /research. Fixed services in the table and configured model providers have their own endpoints. To disable commands, use DISABLE_TOOLS with comma-separated names without the slash. To prevent model requests entirely, leave model variables blank, set DAILY_CALLS=0, and avoid discovery. To work fully offline, avoid browser dictation, network commands and remote services. The optional browser test tool accepts local HTML, not login sessions.

Use small inputs. Individual attached files are limited to 8 MiB with 20 files and 24 MiB total per job. A project file export is limited to 64 MB of current files. Logs and historical versions remain local. Account results can include private information. Passing those results to a hosted model or a message workflow shares the supplied content with that endpoint. Review the entire approval before accepting.

## Extension example

Register trusted Python tools in a module loaded by venom/engine.py. Changes take effect on restart. Keep external actions outside autonomous model selection unless you have a concrete review flow. The approval flag applies to model requests. Direct commands are operator choices and sensitive direct commands also need explicit gating in engine.execute.

~~~python
from .tools import tool

@tool("linecount", "Count lines in attached text")
def linecount(ctx, arg):
    return str(len(ctx.text(arg).splitlines()))
~~~

The local server never imports scripts from Files. Only a developer with access to the source can install Python extensions.

#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK directory}"
tools="${BUILD_TOOLS:-$ANDROID_HOME/build-tools/35.0.0}"
platform="${ANDROID_JAR:-$ANDROID_HOME/platforms/android-35/android.jar}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/java" "$work/classes" "$work/dex"
"$tools/aapt2" compile --dir res -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest AndroidManifest.xml --java "$work/java" "$work/res.zip"
if [ -n "${ECJ_JAR:-}" ]; then
  java -jar "$ECJ_JAR" -proc:none -1.8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" -classpath lib/zxing-core-3.5.3.jar -d "$work/classes" src/*.java "$work/java/io/venom/agent/R.java"
else
  javac -proc:none -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" -classpath lib/zxing-core-3.5.3.jar -d "$work/classes" src/*.java "$work/java/io/venom/agent/R.java"
fi
(cd "$work/classes" && zip -q -r "$work/classes.jar" .)
"$tools/d8" --min-api 26 --lib "$platform" --output "$work/dex" "$work/classes.jar" lib/zxing-core-3.5.3.jar
(cd "$work/dex" && zip -q -0 "$work/raw.apk" classes.dex)
"$tools/zipalign" -f 4 "$work/raw.apk" "$work/aligned.apk"
: "${VENOM_KEYSTORE:?Supply your private signing keystore path}"
: "${VENOM_STOREPASS:?Provide your signing password as an environment variable}"
"$tools/apksigner" sign --ks "$VENOM_KEYSTORE" --ks-pass env:VENOM_STOREPASS --out Venom-Companion-1.3.apk "$work/aligned.apk"
"$tools/apksigner" verify --verbose Venom-Companion-1.3.apk
"$tools/aapt2" dump badging Venom-Companion-1.3.apk | head -12

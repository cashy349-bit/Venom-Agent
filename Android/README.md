# Venom Companion 1.3

The native Android client in this directory pairs with the Python host. It uses Android activities, notifications, a widget, a tile and the share menu. Find the device setup steps in `../use.txt`. A local same-device Termux server is sufficient. A phone connecting to a different computer needs a reachable HTTPS companion endpoint. The browser dashboard is private to the host.

## Pair and use

1. Start Venom Agent with `COMPANION_PORT=8791`. Generate a key in **Studio → Devices**. Include monitor and submit for the main screen. Add notify for events, handOff for task drafts, clipboard for shared text, and scan to submit images.
2. Install `Venom-Companion-1.3.apk` on Android 8 or later. Open **Pair device**, enter the server origin and device key, then use **Save and connect**. Use the origin alone, without a path or the owner's launch fragment. The client permits plain HTTP on loopback only.
3. Submit `/calc 12*7` and tap its result. Text without a slash becomes a plan. The companion supports a limited list of commands. Use the owner dashboard for model and file controls.
4. Share text or images into the application. On scans, preview the photo, tap it to review the upload, and confirm it. The server needs Pillow. For text recognition run `/ocr` on the resulting file with Tesseract installed.
5. The device syncs while the activity is open, every 12 seconds normally and every 60 seconds below 20% battery. The widget shows the last synchronized status. Update notifications require OS permission. Reopen the app after reconnection to send queued jobs. Changing the paired account or clearing the connection resets the local queue. Use **Discard first queued mission** if a job permanently fails.
6. Revoke the key in Studio to stop further server access. **Forget connection** clears local preferences, the queue and the saved token. Pairing preferences live in Android's app-private storage. App backup is disabled.

## New controls in 1.3

- For QR pairing, install qrcode on the host, start the companion listener, and use **Venom OS → Devices**. Choose monitor and submit for regular use, plus control to pause and resume. On the phone, select **Pair device → Scan pairing QR**. Choose Camera or Select screenshot. The camera returns a thumbnail on some devices, so a full-resolution screenshot may work better. Review the server address and confirm within two minutes.
- Tap **Show bubble**, grant the optional display-over-apps permission and tap it again. Drag the V shortcut to move it, tap to open the companion or hold to dismiss. **Hide bubble** also stops it.
- Tap a mission and select **Read aloud** for device speech synthesis. The installed speech engine determines voice availability. **Stop reading** cancels playback.
- With Notifications enabled, the last synced mission offers applicable actions. Control permission is required to pause or resume. **Allow Pause on lock screen** is off by default. The OS can hide these controls and resume always requires unlocking. Refresh while the app is open to get new updates. A bubble alone does not perform background polling.
- At 720 dp of available width, the mission list moves into a second pane. Rotate a tablet to landscape to try the larger layout.

The QR reader uses the bundled ZXing Core 3.5.3 JAR. Its Apache 2.0 license and notice are in lib. The Python host is required for missions, storage and model calls.

## Build with your signing identity

This package contains a preview signed with a one-time key. The APK was verified with APK Signature Schemes v2 and v3. No signing keys are shipped. A differently signed update needs a fresh installation. Sync any queued work first. Keep your own signing key if you want to install future updates in place.

Use a JDK with keytool, Android SDK Platform 35, Build Tools 35.0.0, Bash and zip. Set `ANDROID_HOME` to your SDK. Use a private keystore outside this source directory and run in the Android directory.

```bash
export VENOM_KEYSTORE="$HOME/venom-release.p12"
keytool -genkeypair -alias venom -keyalg RSA -keysize 3072 -validity 3650 -keystore "$VENOM_KEYSTORE" -storetype PKCS12
read -rs -p "Store password > " VENOM_STOREPASS
export VENOM_STOREPASS
bash build.sh
unset VENOM_STOREPASS
```

Run the key generation command once. The script accepts overrides for `BUILD_TOOLS`, `ANDROID_JAR` and an optional Eclipse Java compiler through `ECJ_JAR`. Rebuilding replaces the preview inside this Android folder. Inspect `AndroidManifest.xml`, `src/Home.java`, `src/Quick.java` and `src/Widget.java` to review the native code. Device installation, OS notification delivery and Android UI remain unverified on hardware.

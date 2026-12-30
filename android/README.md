# Android / Trusted Web Activity

MARVIN AI is a PWA/TWA. The hosted domain must use HTTPS and remain available.

1. Deploy the FastAPI app to a public HTTPS host.
2. Add `GEMINI_API_KEY` only to the host environment.
3. Install Node.js and Android Studio.
4. Install Bubblewrap:
   `npm install -g @bubblewrap/cli`
5. Initialize TWA configuration:
   `bubblewrap init --manifest https://YOUR-DOMAIN/manifest.webmanifest`
6. Build:
   `bubblewrap build`
7. Upload the generated `.aab` to Play Console.

Digital Asset Links are required for full browser hiding:

```text
https://YOUR-DOMAIN/.well-known/assetlinks.json
```

The configuration is prepared for `app.marvinai.com`. Set the signing key SHA-256 and host in `twa-manifest.json` after Bubblewrap generates or imports the signing key.

# Set up Google OAuth 2.0 sign-in for CareerSignal

Use this guide to sign in through Google’s hosted form and save a candidate
profile on your computer. CareerSignal uses OpenID Connect (OIDC) on top of
OAuth 2.0 to verify your identity. The fictional demo works without sign-in.

## 1. Prepare the local app

Complete the [local database setup](../README.md#local-database), including
provisioning the application role. Run commands from the repository root.
Keep your existing database and provider settings in the ignored `.env` file.

With the database running, apply the migrations, including **0014** for profiles.

```sh
docker compose run --rm --no-deps migrate
```

If you started Docker Compose with a project name, use that same name here.
For example, for an existing `careersignal-smoke` instance, run
`docker compose -p careersignal-smoke run --rm --no-deps migrate` instead.

## 2. Create a Google Cloud development project

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Click the current project name beside the Google Cloud logo, then **New project**.
   You can also [open the project creation form](https://console.cloud.google.com/projectcreate).
3. Name the project **CareerSignal**. For a personal account, choose **No organization** if offered.
4. Click **Create**. Select **CareerSignal** in the project selector once it is ready.

If you already created the development project, select it and continue.
Use a [separate project for production](https://developers.google.com/identity/protocols/oauth2/policies).

## 3. Configure the Google consent screen

1. Open **APIs and services → OAuth consent screen** or go directly to
   [Google Auth Platform](https://console.cloud.google.com/auth/overview).
   Check that **CareerSignal** is selected.
2. Click **Get started**. If you already see **OAuth overview** with a
   **Create OAuth client** button, continue to step 4 below.
3. Under **App information**, enter **CareerSignal** and your support email.
   For a personal Gmail account, choose **External** under **Audience**.
   Enter your contact email, review the policy, accept it, and click **Create**.
4. For an external app in **Testing**, open **Audience → Test users → Add users**.
   Add the Google email you plan to use and save. You can keep the app in testing.
   CareerSignal separately checks that email in the API.

The app requests only `openid` and `email`. See [Google’s consent screen guide](https://developers.google.com/workspace/guides/configure-oauth-consent).

## 4. Register the callback

1. On **Overview**, click **Create OAuth client**, or open **Clients → Create client**.
2. Choose **Web application** and name the client **CareerSignal Local**.
   This name helps identify the credentials in the console.
3. Leave **Authorized JavaScript origins** empty. The API handles the code exchange.
4. Under **Authorized redirect URIs**, click **Add URI** and paste the exact
   address below, including port 8000 and no trailing slash.

   ```text
   http://127.0.0.1:8000/api/v1/auth/google/callback
   ```

5. Click **Create**. Copy the **Client ID** and **Client secret** into the
   corresponding entries in your local `.env` while they are visible.

## 5. Configure the API

Generate a separate random value for signing browser sessions. Run this once
and keep the result private. Changing it invalidates existing sessions.

```sh
openssl rand -hex 32
```

Update these entries in `.env`. Replace the first four values with your own.
The allowed email must match the verified Google account you will use.
Keep the client secret and session secret distinct. Keep both out of Git,
screenshots, chat, and frontend environment files.

```dotenv
CAREERSIGNAL_GOOGLE_CLIENT_ID=replace-with-google-client-id
CAREERSIGNAL_GOOGLE_CLIENT_SECRET=replace-with-google-client-secret
CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL=replace-with-your-google-email
CAREERSIGNAL_SESSION_SECRET=replace-with-the-64-character-openssl-output
CAREERSIGNAL_GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/api/v1/auth/google/callback
CAREERSIGNAL_WEB_ORIGIN=http://127.0.0.1:5173
CAREERSIGNAL_SESSION_COOKIE_SECURE=false
```

Use `127.0.0.1` consistently in the browser, callback, and web origin.
The session cookie depends on the hostname. The HTTP example is for loopback
development only. HTTPS deployments require secure cookies, a matching scheme
and hostname for both URLs, and a private API.

## 6. Restart and check sign-in availability

Stop the running API with Ctrl+C. Restart it after every change to `.env`.

```sh
uv sync --locked --python 3.12 --extra dev
uv run --env-file .env --no-sync uvicorn careersignal.api:app --host 127.0.0.1 --reload --reload-dir src --no-access-log
```

In a second terminal, start the [Vue dashboard](../README.md#vue-dashboard)
if it is stopped.

```sh
npm --prefix web run dev
```

In a signed-out private window, open the [session check](http://127.0.0.1:5173/api/v1/auth/session).
The expected response is

```json
{"enabled":true,"authenticated":false,"csrf_token":null}
```

This confirms that the API accepts the settings. Google checks the credentials
during sign-in. Keep authenticated session responses private.

## 7. Test the full flow

1. Open [CareerSignal](http://127.0.0.1:5173/), choose **Settings (three horizontal lines) → My Account**, and
   select **Sign in with Google**.
2. Choose the allowed account on Google’s hosted page. After you return,
   check for **Signed in with Google**.
3. Add a fictional skill or goal, select the **Save profile** icon, and
   wait for the saved message.
4. Open **Settings (three horizontal lines) → Sign out**, then sign back in through **My Account** with the same account. Verify
   that the saved values return.
5. Optional, using a disposable profile only, open **Settings (three horizontal lines) → My Account**, select **Delete profile** and
   confirm. This permanently deletes the saved fields and local account mapping
   and signs you out. Your Google account stays intact.

## Troubleshooting

**“Google sign-in configuration is incomplete.”** At least one required
setting is empty. Run this check from the repository root to see names and
presence only.

```sh
uv run --env-file .env --no-sync python - <<'PY'
import os

for name in (
    "CAREERSIGNAL_GOOGLE_CLIENT_ID",
    "CAREERSIGNAL_GOOGLE_CLIENT_SECRET",
    "CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL",
    "CAREERSIGNAL_SESSION_SECRET",
):
    print(name, "OK" if os.getenv(name, "").strip() else "MISSING")
PY
```

Fill in missing entries, restart the API, and retry the session check.
If all four are blank, the API reports `"enabled": false`. A session secret
shorter than 32 characters also fails validation.

| Symptom | What to check |
| --- | --- |
| Sign-in status error or missing sign-in button | Open the session check in step 6. If the API is unreachable, check port 8000 and the Vite proxy. After correcting the error, use the retry icon in Settings → My Account. |
| Google reports `redirect_uri_mismatch` | Compare the URI in **Clients** with the callback in step 4 and `.env`. Check the scheme, host, port, path, and trailing slash. |
| “This Google account is not authorized.” | Choose the verified email configured in `CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL`. |
| Returned to the app signed out | Open the app at `127.0.0.1:5173`, check the cookie setting for HTTP, and start sign-in again in the same browser window. |

## What Google and CareerSignal store

Google handles authentication and decides when to request a second step.
You can [enable Google Authenticator](https://support.google.com/accounts/answer/1066447?hl=en)
on your Google account. CareerSignal cannot verify that a second factor was used.

The API checks your verified email and stores Google’s account identifier
(`sub`) as the identity key. It discards the email and Google tokens.
Your selected skills and structured details stay in the PostgreSQL database
configured by `CAREERSIGNAL_DATABASE_URL`. The sample CV and its source text
remain transient. Signed-in users can [import and review CV skills](../README.md#local-cv-import).

See [the sign-in architecture decision](adr/0016-google-oidc-local-candidate-profiles.md)
and [Google’s OpenID Connect guide](https://developers.google.com/identity/openid-connect/openid-connect).

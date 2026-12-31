# GenGym Instagram auto-poster

Posts to gengymarm, gengymge, gengymapp and gengymarabic every Monday, Wednesday and Friday at about 19:00 Yerevan time. It runs on GitHub, so your Mac can be off.

**Never paste a key into a chat, a file or an issue. Keys go only into GitHub Secrets.**

## Set up once

### 1. Put this folder on GitHub
1. Create a new **public** repository named `gengym-instagram`. It must be public so Instagram can open the images. Upcoming posts are visible to anyone who finds it.
2. In Terminal, inside this folder:
   ```
   git init -b main && git add -A && git commit -m "GenGym auto-poster"
   git remote add origin https://github.com/GorOhan/gengym-instagram.git
   git push -u origin main
   ```
3. Settings > Pages > Deploy from a branch > `main` / root > Save.

### 2. Get the four Instagram keys
1. Open developers.facebook.com, choose My Apps > Create app, and add the Instagram product (API setup with Instagram login).
2. Under App roles, add each of the four accounts as an **Instagram tester**. Accept each invite on Instagram: Settings > Website permissions > Apps and websites > Tester invites.
3. In "Generate access tokens", add each account and allow content publishing. Copy its key straight into GitHub: Settings > Secrets and variables > Actions > **Secrets**:
   - `IG_TOKEN_GENGYMARM`
   - `IG_TOKEN_GENGYMGE`
   - `IG_TOKEN_GENGYMAPP`
   - `IG_TOKEN_GENGYMARABIC`

### 3. Let the keys renew themselves
Keys last 60 days. In GitHub, go to your profile Settings > Developer settings > Fine-grained tokens. Create one for this repository only, with **Secrets: Read and write**. Save it as the secret `SECRETS_PAT`. GitHub emails you before it expires.

### 4. Test without posting
Actions > Publish to Instagram > Run workflow > mode **check**. It should end with "Everything is ready."

## Every week
A new folder in `weeks/` arrives as a pull request. Look at the images and captions. **Merge = yes, publish. Close = no.**

A week is published only if its `plan.json` says `"approved": true` on `main`. Week 1 is set to `false` until you say yes.

To stop everything: Actions > Publish to Instagram > ... > Disable workflow.

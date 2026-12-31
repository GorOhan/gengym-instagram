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

### 2. Get the Instagram keys
The Meta app is called GenGym and uses "API setup with Unified login".
1. In the app: Use cases > Instagram API > API setup with Unified login > **2. Generate access tokens** > Add account. Sign in to each Instagram account.
2. Click Generate token for each account. The key is shown only once.
3. Copy it straight into GitHub: Settings > Secrets and variables > Actions > New repository secret:
   - `IG_TOKEN_GENGYMARM`
   - `IG_TOKEN_GENGYMGE`
   - `IG_TOKEN_GENGYMAPP`
   - `IG_TOKEN_GENGYMARABIC`

   If one key covers all four accounts, save it once as `IG_TOKEN` instead.

These keys are set to never expire. They stop working if you remove the GenGym app from your business or move an account to another business.

### 3. Test without posting
Actions > Publish to Instagram > Run workflow > mode **check**. It should end with "Everything is ready."

## Every week
A new folder in `weeks/` arrives as a pull request. Look at the images and captions. **Merge = yes, publish. Close = no.**

A week is published only if its `plan.json` says `"approved": true` on `main`. Week 1 is set to `false` until you say yes.

To stop everything: Actions > Publish to Instagram > ... > Disable workflow.

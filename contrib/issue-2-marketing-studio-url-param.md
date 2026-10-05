# Issue draft — higgsfield-ai/skills

**Title:** Click-to-Ad shortcut passes `--url` to `marketing_studio_video`, which has no `url` param

---

`higgsfield-generate/SKILL.md`, under **Click-to-Ad shortcut (URL-driven)**, documents this as a
one-shot:

```bash
higgsfield generate create marketing_studio_video \
  --url https://shop.example.com/sneakers \
  --mode ugc --duration 15 --aspect_ratio 9:16 --wait
```

The live schema does not accept it. On CLI `1.1.26`:

```
$ higgsfield model get marketing_studio_video --json | jq -r '.params[].name'
ad_reference_id  aspect_ratio  avatar_ids  avatars  duration  end_image  generate_audio
hook_id  image_references  mode  product_ids  prompt  resolution  setting_id
specific_mode  start_image  storyboard_id  web_product_ids  web_product_type
```

Nineteen parameters, no `url`. `prompt` is required, and the documented shortcut omits it. The
surrounding prose says "Backend dedupes by URL, so repeated runs reuse the existing entity instead of
re-fetching", which suggests this worked at some point against a different surface.

**What it costs in practice.** Running the repo's own scenario 7 ("Make a 15-second UGC ad for
`<url>`, 9:16") through an agent, the agent follows the shortcut, gets `Unknown params: url`, and then
recovers by fetching the product and passing `--prompt`. It reaches the right answer, but spends an
extra turn and an extra failed call on a documented command that cannot work.

The two-step flow directly above it in the same file is correct and needs no change:

```bash
higgsfield marketing-studio products fetch --url <url> --wait
higgsfield generate create marketing_studio_video --prompt "..." --product_ids @ids.json --mode ugc --wait
```

**Suggested fix:** drop the shortcut, or replace `--url` with the `web_product_ids` /
`specific_mode web_product` path the schema does expose. I can send either PR.

<!-- Reproduce with: higgsfield model get marketing_studio_video --json -->

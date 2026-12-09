# Social skill integration and evaluated plugins

## Runtime

`python/src/content_engine/prompts/skills/social_platform_creation.md` is a curated prompt guide loaded by the Writer and Adapter for LinkedIn and Instagram. It is appended after brand-specific database skills, so its evidence, channel-scope, and publication boundaries take precedence over generic defaults. Other channels receive no additional guidance.

The guide keeps only editorial practices that fit ZeroHuman's source-backed, account-scoped workflow. It does not add hook scoring, scheduled content plans, scraping, or community automation. Humanizer scores remain local heuristics and are not a quality or publication gate.

Instagram's Help Center search currently surfaces guidance of up to five tags per post, while Meta's [Instagram publishing API reference](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media/) documents a 30-hashtag caption field. The prompt uses five or fewer as a conservative ceiling for feed/Reel drafts and leaves provider behavior to live preflight. The five-tag limit is not a recommendation to use five tags. The Help Center result is available through [Meta's hashtag help search](https://www.facebook.com/help/instagram/search/?query=hashtags); its full article could not be opened in the current research session.

## Creative Production handoff

Creative Production is an app workflow, not a tool available to the ZeroHuman worker. Use it only when a request has a concrete brief and calls for visual work. The generated file must then be reviewed, assigned to the correct account, and registered with the asset lineage/rights evidence required by that account before it enters a content package. A generated visual is not evidence that a depicted customer, product use, staff member, or event exists. No image was generated as part of this integration.

## YouTube Agent Skill — evaluated, not installed

Source: [Jakeschincariol/youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill/tree/a2feb2104981a375ffd4f87ee04f4f5344ac43c6), inspected on 2026-10-14. This is the YouTube companion to the LinkedIn and Instagram skill packs above. The repository declares the MIT license.

The pack contains eleven editorial skills: script, title/thumbnail pairing, edit planning, comment triage, weekly planning, niche research, retention analysis, Shorts selection, SEO, chapters and channel audit. It also provides six Python utilities for hook scoring, title/thumbnail linting, transcript edit decisions, chapters, retention CSV analysis and niche outlier ranking. The README describes these utilities as dependency-free; this session inspected only `hookscore.py`, whose imports use Python's standard library and which reads the adjacent `hooks.json` resource.

Inspection scope: README, `skills/yt-shorts/SKILL.md` and `skills/yt-script/hookscore.py`. No complete code audit, utility execution, installation or runtime integration was performed. A future integration must inspect the remaining selected files and preserve their license attribution.

Potential use for the current LinkedIn/Instagram priority: source-backed hooks/scripts, self-contained moments from long-video transcripts, and adaptation into Reel drafts or LinkedIn video copy. The Shorts guide asks for timecoded candidates, a new opening line, on-screen text, a loop point and vertical framing notes; it does not cut or render video. YouTube-specific chapter, SEO and retention rules should remain scoped to YouTube rather than becoming LinkedIn/Instagram defaults.

Boundaries: the pack does not upload, schedule or publish. Comment/reply guidance does not authorize posting replies or community automation. Hook scores are heuristics, not predictions of reach or virality; the README explicitly reports weak separation between a creator's hits and misses. Any future adoption must retain ZeroHuman's evidence, brand/account scope, asset rights and human approval gates. Nothing from this pack currently enters Writer, Adapter, the restricted worker or Postiz.

## Sources and license

Curated from these MIT-licensed repositories, inspected at the listed commits on 2026-10-13:

- Instagram Agent Skill: https://github.com/Jakeschincariol/instagram-agent-skill/tree/d03c56bb598be770c60b201f94237e5d1a4268a6
- LinkedIn Agent Skill: https://github.com/Jakeschincariol/linkedin-agent-skill/tree/add2c23882fe79180737d242ff80a5da205eda6a

No upstream scripts or skill files were copied into the runtime. The adapted guidance focuses on source fidelity, platform-native editorial structure, conservative hashtag use, and honest limits of heuristic scoring. Upstream recommendations about fixed schedules, engagement activity, scoring thresholds, and account interaction were not adopted.

The upstream repositories carry this MIT notice:

```text
MIT License

Copyright (c) 2026 Jake Schincariol

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

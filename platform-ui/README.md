# Shorts and Reels layout defaults

The skill reads [published.json](published.json) locally. No account, emulator, screenshot, installation or per-run web request is needed for either platform. These are working guides on a 1080 × 1920 canvas. Real controls can move with the device, caption and app version.

| Placement | Text area from left and top to right and bottom | Basis |
|---|---|---|
| Shorts, organic | 70, 200 to 920, 1500 | [Mobile player measurements and recommended margins](https://schedulenchill.com/blog/youtube-shorts-dimensions). The lower button column starts at y 960. [YouTube describes visual guides](https://support.google.com/youtube/answer/16215842?hl=en). |
| Reels, organic | 60, 180 to 890, 1600 | [Independent Android Reels measurements](https://pulkitediting.com/blog/instagram-reels-safe-zone/). We use the recommended headline start and keep the right rail clear from y 800. |
| Shorts, paid | 48, 288 to 888, 1248 | Transparent region of [Google’s vertical overlay](https://services.google.com/fh/files/misc/youtubesafezoneoverlay_vertical_final.png) from [Google Ads](https://support.google.com/google-ads/answer/13547298?hl=en). |
| Reels, paid | 65, 269 to 890, 1248 | [Meta video ads guidance](https://business-auth.facebook.com/business/ads-guide/update/video/instagram-reels/outcome-engagement) rounded inward. We also protect the organic action column. |

## Selection

Organic is automatic. When the brief specifies a paid placement, the host sets `"ui_layouts":{"instagram":["ad"]}` in request.json before binding. Use `["organic","ad"]` for a shared export. The same options apply to youtube. When only the creative style is specified, keep the selected distribution channel. Never label an internet reference as a measured device screenshot.

The runner combines obstructions and intersects text regions. Text stays inside the reported rectangle. Key action may extend into the clear area above the button rail. Decorative backgrounds may fill the screen. Use `python -B scripts/layouts.py show youtube organic` to inspect the source and geometry.

## Maintenance

References checked 20 December 2026 UTC. At a skill release or after a credible report of a redesign, check the linked sources once and update the shared data and regression fixtures if coordinates change. Record the check date. Routine runs use the bundled data offline. No periodic setup or forced monthly expiry applies to these public guides. Named custom profiles from earlier versions remain separate.

## Motion and approval

Call `projectBounds(THREE, frames, atFrame)` from a local geometry pass. Supply the same frame transforms as the scene. Each call to atFrame returns the active camera and targets such as `{id:"lead",kind:"face",object:head,padding:6}`. Padding uses source pixels. Append the returned intervals to scene.json bounds together with any independently measured text and effects. This helper projects world-space boxes, including corners. It cannot see shader displacements, hidden surfaces or outside captions. Mark those separately. No media is produced by the helper.

Use the slot's .ui-overlay.svg when inspecting the samples and exact export. A geometry change rechecks collisions. On an unchanged cut it preserves existing sample and review receipts. If the layout changed before rendering and the rough review used the old layout, inspect the original samples against the new overlay and supply ui-check.json with the fields in .ui-needed.json, verdict PASS and concrete evidence. After rendering, a changed layout requires inspection against the new overlay and renewed acceptance of the updated bundle. Prior failures still block. A change to the actual scene follows normal repair and review rules.

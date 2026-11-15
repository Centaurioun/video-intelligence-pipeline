# Algorithm comparison

- **Grayscale:** 3 groups / 6 source memberships at 90%; 17 / 43 at 85%; 21 / 107 at 80%.
- **pHash:** zero groups at every requested threshold from 100% to 80% using seven samples and `PHashRequiredMatchingSampleRatio=0.6`.
- **Combined:** same standard-duration group memberships as grayscale at all seven thresholds. Native flags include `GrayscaleMatched`; no pHash-only or both flag was observed. Under VDF's OR combined rule, this corpus offers no evidence of pHash adding detections at the tested settings.
- **DINOv2 full video:** no groups at 98% or 94%; one two-item group at 90%; two two-item groups at 85% and 80%. Item-level output values were 93.77784 and 87.57518. Treat as method-specific VDF outputs, not calibrated probabilities or a generally complete pair score.
- **AI visual partial:** four groups / ten item memberships; item flags include `PartialClip, AiMatched`. Reported offsets are approximate seconds.
- **Audio partial:** with VDF visual confirmation enabled, six groups / 19 memberships; explicit `--partial-clip-require-visual=false` produced one 18-item group. The large audio-only group is an audio relation/grouping signal, not 153 observed pairwise matches.

The default sampling positions for seven thumbnails are 0.125 through 0.875 of duration, evenly spaced and excluding endpoints. The one-frame run samples the midpoint. Comparison results remain confined to their exact profile, threshold, cache, and configuration.

# FAQ

## What is the yield curve?

The yield curve plots Treasury yields against their maturities. A normal
(upward-sloping) curve indicates that longer-term bonds offer higher yields
to compensate for duration risk. An inverted curve, where short-term yields
exceed long-term yields, has historically preceded recessions.

## What is term premium?

Term premium is the excess return investors require for holding longer-term
bonds rather than rolling over short-term bonds. It reflects compensation
for interest rate risk, inflation uncertainty, and supply/demand dynamics.

## How often is the data updated?

The sources are updated on business days, but this pipeline stops at
December 31, 2025, so that everyone who builds it gets the same dates. The cutoff
is `END_DATE` in the pull scripts in `src/`.

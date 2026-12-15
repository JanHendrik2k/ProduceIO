# Sigma

Sigma uses the approved [round Σ concept](../concepts/minimal-sigma/round.svg). Its flat mint stroke, small eyes, and dark mouth stay recognizable at emoji size. The body and face share the same compact silhouette in every expression.

Use [AnimatedSigma.tsx](AnimatedSigma.tsx) to drive the face and posture with the episode's frame clock. Set `gaze` to a signed horizontal and vertical direction, `level` to speech energy, and `emphasis` to the strength of a reaction. The `mood` choices are idle, curious, and happy. Blinks run automatically unless the episode supplies `blink`, where 0 means open and 1 means closed.

The pose PNGs share a transparent 160:180 artboard and the component's anchor. A pointing pose directs its gaze toward the mathematics.

# The high fidelity grade

The same toon style as always (glossy toy parts, a dark outline, bright colours), drawn the way a careful artist would. The plain grade is quick to build and shows its seams: a mouth that sticks out of a face, hands that are not there or float beside what they hold, parts that cut into each other, an empty world. The high fidelity grade has none of that. It costs about twice the render time and more care when the stage is built, once per format.

`fine.tsx` holds the tools. `FINE-EXAMPLE.tsx` is one finished picture made with them: learn how it is built, never copy what is in it.

## True to the character

High fidelity means the same character in a better made world. It never means a new character, and never a more human one.

- **A character that already exists keeps its design.** Draw it with its own part from the brand's files or the stage: the same shape, limbs and face. Clean joins, smooth surfaces, light and better acting are welcome; new anatomy is not (on 23 Dec 2026 one worker was re-sculpted six times with fingers, fists and pipe arms: every blind viewer preferred the original and twice saw a rude shape). A new story may have a new character: design it for its part, with a clear outline, big readable eyes and few, large forms.
- **Repair a named fault only.** If the user or a viewer names something on the character that is wrong (a mouth that pokes out in one pose, a hand that misses what it holds), repair that one thing on the character's own part and change nothing else.
- **A character that does not exist yet** is designed simply: one clear body, limbs that are short, thick and tapered and grow out of the body, ends that are soft mitten shapes, the same dark outline on every part including brows and feet, feet that read as feet. Best without fingers, teeth, knees or neck, unless the brand's own design has them. `surface()` in `fine.tsx` puts a mouth, a tongue, a badge or a strap on the skin of a body, so that nothing pokes out.
- **A blind viewer looks before the user does.** Give the plain version and the new one, side by side, to someone who knows nothing and ask: is it the same character, do the limbs look natural for it, does anything cut through anything, does any shape seen alone look rude, which looks more carefully made. Show the user only a version whose character the viewer did not prefer in the plain one.

## What to build, part by part

1. **The character**: see above. The same design, made cleaner: the mouth lies on the skin, limbs join without a gap or a cut, surfaces are smooth. No new anatomy.
2. **What it carries, holds and stands on must be clean.** Before drawing a new pose, look at how the plain version does it and keep that. A thing held across the front of a body at hip height usually looks weak: it reads badly whatever the hands look like. Carry it the way the character was designed to (on a back frame, on a cart, under an arm, overhead).
3. **Look at the outline of every small part by itself.** A lone upright rounded rod, two balls side by side, a tube with a rounded tip: shapes like these read as body parts and ruin the film, however correct they are as geometry.
4. **Painted surfaces.** Wood has grain (`wood`), bark is bark, a cut log shows its rings, leaves and needles have strokes, cloth has a weave. Paint what the brand's world needs with `paint` and `strokes`. Flat single colours stay only on skin and on small glossy parts.
5. **Props made of their real parts.** A sign is planks with nails on posts. A pile is held by stakes. A stump has roots. A tool has a handle and a head of another material. Three to six parts each: enough to be believed, not a model kit.
6. **A ground that is alive, with what belongs there.** A painted ground under a `Lawn`, a few flowers, stones, and the traces of what happens in this world (chips where wood is cut, crumbs where someone eats, footprints where someone walks). One or two small living things (a bird, a butterfly). Nothing that is only decoration from another world.
7. **Depth.** More of the world behind the action (trees, houses, hills), far things paler than near ones, clouds, a sun glow in the sky. A cool light from behind the subject and a warm one from the front, next to the kit's `Lights`. Keep the story's own things the brightest and sharpest in the picture.

## Still the same film

- Everything stays a function of the frame. A lawn does not wave unless the scene makes it.
- The brand name, the captions, the safe area, the surprise pause and every other rule of RULES.md hold unchanged.
- The stage exports stay the same kind of thing (cast, props, set, moves), so stories and shot lists work on a fine stage exactly as on a plain one.

## When you look at your frames

Check each of these, and fix what fails: Does any part of a face stick out of it or leave a gap? Does every hand touch what it holds, and every foot the ground? Does any part cut through another? Is any large surface one flat colour that should have a texture? Is the ground behind and in front of the action alive? Is anything there that does not belong to this world? Did the character get anatomy its design does not have? Does any small part, seen alone, look like something rude?

# Can a Perfect Box Hide a Distorted Camera Input?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![A six-unit square maps to a tall rectangle or a smaller square. Both boxes return to the same source coordinates.](cover.png)

*An aligned overlay and an upright preview are reassuring. What would you see if you inspected the pixels just before inference?*

## The window size turned out to be a model setting

If I change the size of a preview window, should I have to repeat my detector evaluation?

I used to put that question fairly low on my list. Then I followed a frame through an existing camera application. The application resized the captured image to a configured display size. It kept a copy for drawing boxes and used the resized image to prepare the detector input. A setting I would have looked for in the user interface had a direct route to the first layer of the model.

There was a good reason that arrangement could look harmless. An earlier camera format and the display had the same aspect ratio. A wider input exposed the difference. The final resize preserved proportions and added padding, exactly what I expected from a letterbox operation. By the time it ran, the proportions had already changed.

I found a second reason to distrust the preview while comparing camera tests. In one demonstration the image looked upright. In a different run the evidence at the model input pointed to a rotation of 180 degrees. The two observations came from different paths with different correction settings. Treating them as a matched pair would have given me a very convincing story about the wrong experiment.

So I built a small exercise with a square, four corner marks and a deliberately inconvenient display size. All the dimensions and pixel values below are synthetic. You can run it with Python on a laptop. I want three independent answers. Which way is up? What shape did the object become? Can we map a detection back to the frame it belongs to?

## Put a mark where a mirror and a rotation disagree

The fixture is a grayscale image 24 pixels wide and 12 high. Read the corners across the top row first, then across the bottom. The values are 40, 80, 120 and 160. A square with an intensity of 240 sits to the left of center on a background of 0. I chose the square’s vertical position to make a weak test pass.

Flip the image left to right. The upper left mark moves to the upper right. Flip it top to bottom instead and the mark moves to the lower left. Turn the image through 180 degrees and it moves to the lower right. The program prints the four values in reverse order for that last case.

Now look only at the square. It sits halfway down the frame, so a left-right flip puts its box in exactly the same place as a half-turn. A top-bottom flip leaves its box where it started. If I had built my regression test around the box alone, I could have approved the wrong camera correction.

The exercise simulates a camera mounted upside down. The capture buffer starts with the marks in the order 160, 120, 80, 40. Give the preview a half-turn after the paths split. Its marks now read 40, 80, 120, 160. The source feeding the model still starts at 160. The program also compares the two padded input arrays. They differ even though the preview passes the visual check.

There’s another way to get there. Imagine a startup routine that corrects the sensor output. A second correction in the application would put the frame upside down again. I draw the path from the sensor through capture and the shared buffer, then follow each branch separately. For every transform I write down where it runs, which input it accepts and whether it survives a restart.

## What the camera evidence actually established

The upright demonstration used sensor correction. A separate check with correction off showed inverted lettering on an input prepared outside the application. In a run of the installed inference application using the built-in camera, the brightness ordering in a sampled input agreed with that rotated reference. That was indirect evidence about the orientation at the model boundary. I didn’t have a synchronized view of the display and the saved image for that run. The normally configured stream yielded no frames during the check.

That distinction changed my proposed fix. I’d put a large asymmetric card in view and follow one identified exposure through the actual startup path. Capture the pixel order just after acquisition, before the branch, at the preview and immediately before inference. If the application saves a separate copy, include it. Use patches large enough to survive downsampling. For a padded tensor inspect the corners of the image content. The outer corners may all be padding.

Compare those observations with actual training samples. The configuration I reviewed enabled left-right flips while top-bottom flips and angle augmentation were disabled. It couldn’t tell me the original orientation of every image. I would replay each reviewed frame upright and rotated, transform its annotations along with it and keep the detector fixed. So far the evidence suggests a difference in orientation between the tested configurations. I can’t put a number on its cost in missed detections.

## Follow the edges of the square

Set orientation aside and start both resize paths from the same upright source. In continuous edge coordinates the square runs from (3, 3) to (9, 9). Its right and bottom edges are exclusive. This convention is worth stating before mixing pixel indices with boxes.

For a half-turn, a pixel at index x moves to 23 − x. An edge at coordinate x moves to 24 − x. The left edge of the rotated box comes from the old right edge. Its new horizontal interval is [15, 21), covering columns 15 through 20. Subtracting from 23 for the edges would shift the box by one pixel. A matching mistake in the inverse could even pass a round trip. The test checks the occupied columns directly.

Now resize the upright frame to a 12 × 9 display buffer. Horizontal distances halve. Vertical distances retain three quarters of their original length. Fit that result inside a 16 × 16 tensor and the content occupies 16 × 12, with two rows of padding above and two below. Across both operations, horizontal distances scale by two thirds and vertical distances stay unchanged.

The square arrives at (2, 5) through (6, 11). It is four units wide and six high. Subtract two from each vertical edge and divide the horizontal edges by two thirds. The original square comes back. A correctly aligned overlay would be entirely consistent with a detector that saw a tall rectangle.

Now fit the source straight into the same tensor while preserving its proportions. The content occupies 16 × 8, with four rows above and four below. The new box runs from (2, 6) to (6, 10). It’s square again, and its area has fallen from 24 to 16 square units. The detector gets less area to work with. I would check the smallest objects separately before calling that a win.

## Hold the geometry still and change the sampling

The comparison above changed both the shape of the content and how often the pixels were sampled. To separate those questions, go straight from 24 × 12 to 16 × 12, accepting the same distortion as the display path. Add the same two rows at the top and bottom. The predicted location of the annotation is unchanged.

The script uses floating-point bilinear interpolation with half-pixel centers and clamps samples at the boundary. At canvas pixel (2, 5), the direct resize samples inside the bright square and returns 240. Going through the display buffer gives 140.9375. At (3, 7) the two paths agree. Sampling only the center would have hidden the difference at the edge.

For a hand check, the display step leaves the first bright boundary column at half intensity in the horizontal direction. The next resize mixes that column with its fully bright neighbor. The resulting horizontal fraction is 11/16. The vertical fraction at the same sample is 41/48. Multiply both by 240 to get 140.9375. These are values from the toy sampler. A library that rounds to integers between passes may give a different answer.

I’d compare these two paths first on a fixed set of source frames. Then, holding the single resize fixed as a method, switch from stretching to preserving proportions. That change affects shape, size and padding together, so it tests the resize policy as a whole. Compare pixels, scores and matched object IDs at each step. Keep color conversion, decoder, model and thresholds fixed. An edge difference alone says nothing about whether a trained detector will change its decision.

## Break the inverse on purpose

Take the tall box from the display path and apply the inverse for the directly letterboxed image. The horizontal edges still come back correctly. The vertical edges become 1.5 and 10.5 instead of 3 and 9. That’s a useful failure because the box stays inside the frame. Clipping won’t flag it.

Carry the actual content dimensions and padding with the frame and inference request. Record the coordinate system the consumer expects. Undoing the last resize may be enough to draw on a display copy. A consumer working on the capture buffer also needs the first resize undone. If the image was rotated, include the inverse rotation in the right order. Inspect unclipped edges, then decide what happens to a box lying entirely in padding. A zero-area box can still increment a count if the code checks only the score.

My preferred design branches from a frame with a documented orientation and gives inference its own resize. That can cost an extra buffer or another pass over the source. I’d measure the cost under load and repeat the test after restarting and switching sources. Change the preview dimensions alone and check that the model tensor stays identical. Then check that the boxes land on the right objects in each view. I check both conditions independently.

## Reproduce the exercise

[Replay instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/12-camera-input-geometry/README.md)

[Frame transforms](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/12-camera-input-geometry/src/check_frame.py)

[Synthetic input](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/12-camera-input-geometry/fixtures/frame.json)

[Boundary tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/12-camera-input-geometry/tests/test_check_frame.py)

[Design decision](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/12-camera-input-geometry/ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/12-camera-input-geometry/src/geometry.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/12-camera-input-geometry/tests/test_geometry.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/12-camera-input-geometry/src/check_frame.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/12-camera-input-geometry/README.md#c11-host-exercise)

Silent Waters | interactive synthetic study

Open Open-Replay.html locally. No installation or online map tiles required.
Select a glowing beacon, drag to orbit, scroll to zoom, or use Next site. Press Reveal depths to see missed threshold crossings. Research opens the previous evidence dashboard. Sound is opt-in and plays short tones based on reporting estimates.

The procedural islands and buildings do not represent real geography. Water and rain are visual effects, not a hydraulic model. Only synthetic replay uses this scene. No NYC emergency predictions are made. On devices without WebGL2, use the research view.

The included bundle uses Three.js 0.180.0 (web/THREE-LICENSE.txt). To regenerate from the project root with Node and Python:
npm install --no-save three@0.180.0 esbuild
npx esbuild web/city.js --bundle --minify --outfile=web/city.bundle
python web/build.py
python -m lab.export

The existing Docker instructions still apply. Rebuild the replay service to replace the previous UI.

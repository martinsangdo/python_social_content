# Generate a video project from a topic

Use the renderer dependencies below plus Requests and Beautiful Soup. No API key is required.

    python3 -m pip install requests beautifulsoup4
    python3 research.py "Red panda"
    python3 video.py topics/red-panda/video.json

The first script sends the topic to English Wikipedia and checks article photos on Wikimedia Commons. It writes video.json, downloaded JPEGs and credits.txt into a new directory under topics. The second script renders video.mp4 there. Existing project directories are preserved. For example, the Red panda example is already included, so use a fresh output name to research it again.

    python3 research.py "Red panda" --scenes 4 -o topics/red-panda-new

Choose a specific encyclopedia subject. The script selects up to five short sentences by default (1–10 with --scenes) from one English article, preferring different sections. It does not independently verify claims, calculate rankings or search news. Check the matched article, wording and context. Edit the JSON before rendering if needed.

The script checks up to 40 article-linked Commons JPEGs for photographic metadata and an explicit CC0, CC BY or CC BY-SA license. Photos are matched by article section. Some scenes may have no photo. Metadata cannot guarantee authenticity, subject match or rights clearance. Check each linked source and license before publishing. Include credits.txt in the description, note any additional edits, and follow ShareAlike terms for adaptations. See [Commons reuse guidance](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia).

Run python3 -m unittest test_research test_video test_video_common for offline checks.

# Make an animated video from JSON

Use Python 3.10+, Pillow, NumPy, FFmpeg on PATH and the macOS Arial Bold font. From this directory run

    python3 -m pip install Pillow numpy
    python3 video.py topics/my_topic.json --new

Edit topics/my_topic.json to replace the example content. Then run

    python3 video.py topics/my_topic.json --check
    python3 video.py topics/my_topic.json

The first command checks fields, photo files and sampled layouts without encoding. The second produces topics/my_topic.mp4 at 1920×1080 and 24 fps. Use -o another.mp4 for a different destination. Rendering replaces an existing output only after encoding succeeds. The --new command refuses to overwrite an existing JSON file.

## Topic format

See [focus.json](topics/focus.json) for a text explainer with music and [photos.json](topics/photos.json) for a silent photo comparison. A minimal topic looks like this

    {
      "title": "Growing herbs",
      "scenes": [
        {"title": "Choose a pot", "text": "Look for drainage holes.", "duration": 3},
        {"title": "Pick a spot", "text": "Check the light your herb needs."}
      ]
    }

- Provide a title and one or more scenes in playback order. Optional description and tags (a list of strings) are embedded with the title in the MP4. Set accent to a hex color like #68DFBE and music to false for silence. Music defaults to the generated instrumental track.
- Each scene needs a title. Duration defaults to 4 whole seconds. Set duration to an integer of at least 1. The bottom indicator tracks scene progress.
- For a regular scene add optional text, image and value. Use \n to separate up to three short lines. Image paths are local and relative to the JSON file. Photos slide in and numbers count up. The script does not fetch content.
- For a comparison scene supply bars with 1 to 10 label and nonnegative value pairs in display order. All bars start at zero and share the largest value as their scale. Use the same units throughout. Chart values are independent of earlier scenes.
- Set prefix, suffix and decimals (0 to 6, default 0) on the scene to format a counter or all chart labels. Values must be JSON numbers.
- Optional source per scene and credit for regular scenes stay in JSON for reference. Include required attribution separately when publishing.

Run python3 -m unittest test_video test_video_common for the renderer tests.

# The most expensive car from each brand

Play brands.mp4 for a 40-second animated countdown of ten selected brands, researched on 15 December 2026. The final ten seconds compare all ten prices on one linear scale and are exported separately as brand_comparison.mp4. Photos may show different chassis or related variants. The Rolls-Royce, Pagani and Ferrari shots identify the pictured variant separately. Paste brand_credits.txt into the YouTube description when sharing the full video. Keep license notices and apply the indicated ShareAlike licenses to adaptations of those photos. Run python3 brands.py with the same dependencies as infographic.py.

brand_sales.csv links the highest publicly documented auction result found for each marque, including invitation-only auctions with published results. Prices use reported nominal USD at the time of sale, rounded to $0.01 million for display. Currency conversions can vary by source. Private deals, estimates and retail commissions are excluded. The earlier cuts below retain their original 2025 cutoff.

# Top 10 Most Expensive Cars in the World

Play infographic.mp4 for a 30-second overview with music and no narration. Five animated scenes show the record, runner-up, brand split, combined Ferrari prices and total. Run python3 infographic.py with Pillow, NumPy, FFmpeg and the macOS Arial Bold font to rebuild. Include credits.txt when sharing. This cut uses only 9.jpg, cropped from Alexander Migl’s photo under CC BY-SA 4.0.

For the narrated countdown, play countdown.mp4. The countdown covers auction sales through 31 December 2025. Include credits.txt with the video when sharing. Photos illustrate models and related cars.

On macOS, install Pillow with python3 -m pip install Pillow and have ffmpeg and ffprobe on PATH. Run python3 render.py here to rebuild from the included audio. To change narration, edit script.txt keeping the same paragraph and line structure, then run python3 voice.py before rendering. Both commands replace generated files. The shared car data is in ranking.py and the countdown layouts are in render.py.

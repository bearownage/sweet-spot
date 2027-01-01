# Sweet Spot
Open dist/index.html directly, or run python -m http.server 8080 --bind 127.0.0.1 --directory dist and visit http://127.0.0.1:8080. No build needed.

The recorded Jan 1 2027 Burbank 16 Avengers data has twelve maps, seven after 5 PM. Blocked seats include accessible spaces and companions. Replay uses the earlier scoring model. Run python refresh.py to restore the snapshot. The UI uses Pacific calendar weekdays, strictly after 5 PM Monday through Friday and after noon Saturday and Sunday, including holidays by day of week.

## Local data updates
Python 3.10+, installed Chrome. Where permitted by AMC, run in a separate terminal:

    python -m pip install playwright tzdata
    python refresh.py --once --channel chrome
    python refresh.py --hourly --channel chrome

Choose one update mode. Edge users can substitute msedge. Hourly starts immediately, then runs every hour until stopped with Ctrl+C or a failure. It discovers today's linked movies at Burbank, skips past and out-of-window times, and replaces dist/data.js only after completing the scan. The HTTP dashboard checks the local file every minute. File previews need a manual reload. This does not update a separately hosted static copy. Do not commit refreshed data inadvertently. The all-title collector is experimental and may fail if AMC changes markup, omits links, or limits access. No access rights are granted by this project.

## Codex
Open the extracted folder in Codex. Start with python -m unittest. UI in dist/app.js and dist/index.html. Data collector in refresh.py. Scoring in sweet_spot.py. burbank.py and maps.json support replay of the 12 original maps. Keep the shared time policy consistent between Python and JS. Next validate discovery with an authorized feed and add theater selection.

To create a private GitHub repo if it does not already exist, sign into gh as bearownage and run from the extracted folder:

    git init -b main
    git add .
    git commit -m "Build Sweet Spot Burbank dashboard"
    gh repo create bearownage/sweet-spot --private --source=. --remote=origin --push

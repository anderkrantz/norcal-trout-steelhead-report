# NorCal trout and steelhead report list

Live site: https://anderkrantz.github.io/norcal-trout-steelhead-report/

To update: replace `report.md` with a fresh Markdown export of the Claude Doc, then run `pip install markdown && python3 build.py .` and commit `index.html`. Change the date on the report's second line too, because the page shows it as "Updated".

The page is a map beside a list of rivers. `build.py` does the sorting:

- Rows are grouped by river from the Location column. Add a new river to `RIVERS` in `build.py`; until then it gets an entry of its own.
- Every map link needs `ll=lat,lng` to get a pin.
- Ratings come from the report's wording, such as "The Lower Sac, Yuba and Pit are fishing best", "Rated fair", "sparse", "blow out" or "Jan 1 steelhead opener". Reports more than 21 days older than the date line count as older. The build prints each river's rating, so check that list before you publish. "Won’t fish" reads as High water, "season ... closed" as Season closed, and sentences that start with "Before" (how it fished before a storm) are ignored for the rating.

This `build.py` is only for this site. The striper site has its own.

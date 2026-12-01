# mjzle.com

The source for [mjzle.com](https://mjzle.com): a [Hugo](https://gohugo.io)
static site, hosted free on GitHub Pages. Every push to `main` runs the tests,
builds the site and publishes it, usually within a couple of minutes.

## Add a project

1. Make a folder for it under `content/portfolio/` or
   `content/personal-projects/`. The folder name becomes the URL, so
   `content/portfolio/new-chair/` is published at `mjzle.com/portfolio/new-chair`.
2. Put the photos in that folder, plus an `index.md` like this:

   ```markdown
   ---
   title: "New Chair"
   weight: 5
   thumb: "chair-front.jpg"
   ---

   # A New Chair

   A few sentences about it.

   ![Front view](chair-front.jpg)

   {{< gallery >}}
   ![](chair-side.jpg)
   ![](chair-back.jpg)
   {{< /gallery >}}
   ```

   - Name photos in lowercase with hyphens and no spaces (`chair-front.jpg`,
     not `Chair Front.JPG`). A filename with a space won't show on the page;
     the tests catch it and the deploy stops, naming the page.
   - Phone photos are fine as they are: sideways ones are turned upright, and
     big ones are shrunk for the page and the full-size view.
   - `weight` sets the order on the section page and the Previous/Next links
     (lowest first).
   - `thumb` is the photo used for the tile on the section page.
   - Wrap two or more photos in `{{< gallery >}}` to show them as a grid.
     Every photo opens full size when clicked.
   - A YouTube video: `{{< youtube VIDEO_ID >}}`.
3. Commit and push (or upload the files on github.com). The site updates itself.

Large photos are fine: the build makes small copies for the page and links the
original for the full-size view.

## Change other things

- **Text on any page:** edit that page's `index.md` (or `_index.md`) in `content/`.
- **Menu, footer details, Instagram link:** `hugo.toml`.
- **Look:** `assets/css/site.css`. **Page structure:** `layouts/`.

## Preview on your computer

Install Hugo (`winget install Hugo.Hugo.Extended`), then from this folder:

```
hugo server
```

and open http://localhost:1313. Run the tests with
`pip install -r requirements-dev.txt` and `python -m pytest`.

## History

The site was moved off Squarespace in December 2026. The design and plan are in
`docs/superpowers/`. `tools/import_squarespace.py` did the one-time copy of
the old pages and images, and isn't needed for normal edits.

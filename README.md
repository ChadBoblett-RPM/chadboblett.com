# chadboblett.com
Static site for Chad Boblett, hosted on GitHub Pages with the custom domain chadboblett.com.

## Rebuild generated files

After editing `media.json`, refresh YouTube thumbnails and pre-render the media library:

```
python3 scripts/fetch-youtube-thumbnails.py
python3 scripts/build-media-library.py
```

To rebuild the media kit PDF from `/media-kit/`:

```
python3 -m http.server 8765
python3 scripts/build-media-kit-pdf.py --url http://127.0.0.1:8765/media-kit/
```

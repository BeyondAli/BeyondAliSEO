# Optional paid data

BeyondAliSEO works without any account. If you have a [DataForSEO](https://dataforseo.com/) account, the `data` command adds three things a crawl cannot measure:

| Command | You get |
|---|---|
| `data keywords` | Monthly search volume, ad competition and cost per click |
| `data rankings` | Keywords a domain ranks for, with position, volume, page and estimated visits |
| `data backlinks` | Total backlinks, linking domains, broken links and the provider's own rank |

## Set it up

Get your API login and password from your DataForSEO account, then set them in your own terminal. Never paste them into a chat or save them in a project file.

```sh
export DATAFORSEO_LOGIN="your-login"
export DATAFORSEO_PASSWORD="your-api-password"
```

On Windows PowerShell use `$env:DATAFORSEO_LOGIN="your-login"`.

## See it before you pay

Without `--confirm-paid`, nothing is sent. You see the exact request instead:

```sh
python3 scripts/run.py data keywords --keyword "emergency plumber" \
  --location "United Kingdom" --language "English" --out ../client-runs/volumes
```

Add `--sandbox` to test with free dummy data, or `--confirm-paid` to send one billed request:

```sh
python3 scripts/run.py data rankings --target example.com \
  --location "United Kingdom" --language "English" --confirm-paid --out ../client-runs/rankings
```

## Cost controls

- One command sends at most one request, and failed requests are never retried automatically.
- Search volume costs the same for 1 or 1,000 keywords, so put them in one `--keywords-file`.
- The actual cost is saved as `cost_usd` in `data.json`.
- Check [current prices](https://dataforseo.com/pricing) before large jobs.

## Read the numbers carefully

- Google Ads groups similar keywords, so several can share one volume.
- Rankings come from the provider's stored results, not a live search.
- Estimated visits are modelled. Use Search Console for real clicks.
- The backlink rank is DataForSEO's own metric. It is not DA or DR.

Each run saves `data.csv`, `data.json` and the full `response.json`.

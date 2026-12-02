# Switching mjzle.com from Squarespace to GitHub Pages

Order matters: the old site stays up until the new one is confirmed working, so
there is no downtime. Run `python tools/check_live.py` at any point to see
where things stand. It exits 0 only when everything is on GitHub Pages.

## Stage A: set up (any time)

- [ ] **Squarespace auto-renew off.** Squarespace → Settings → Billing → the
  website subscription → turn off auto-renew. The site stays up until the paid
  term ends. Leave the *domain's* auto-renew alone until the transfer
  (Stage C) is done.
- [ ] **Cloudflare account.** Sign up at dash.cloudflare.com (free) →
  *Add a domain* → `mjzle.com` → *Free* plan. Let it scan the current records.
- [ ] **Check the imported records.** They should match Squarespace's
  today, so the old site keeps working:

  | Type | Name | Content | Proxy |
  |---|---|---|---|
  | A | `@` | 198.185.159.144 | DNS only (grey) |
  | A | `@` | 198.185.159.145 | DNS only (grey) |
  | A | `@` | 198.49.23.144 | DNS only (grey) |
  | A | `@` | 198.49.23.145 | DNS only (grey) |
  | CNAME | `www` | ext-sq.squarespace.com | DNS only (grey) |

  Set every record to **DNS only** (click the orange cloud so it turns grey).
- [ ] **Nameservers.** Cloudflare shows two nameservers
  (`something.ns.cloudflare.com`). At Squarespace → Domains → mjzle.com →
  DNS → Nameservers → use custom nameservers, replace the existing ones
  with Cloudflare's two, and save.
- [ ] **Wait for "Active".** Cloudflare emails you when the domain is active
  (minutes to a few hours). The site still shows Squarespace's version.

## Stage B: point the domain at GitHub (a quiet time, e.g. late evening)

- [ ] **Verify the domain in GitHub.** github.com → your avatar → Settings →
  Pages → *Add a domain* → `mjzle.com`. GitHub shows a TXT record. Add it in
  Cloudflare (Type TXT, the name and value GitHub shows), then click
  *Verify* in GitHub. This stops any other GitHub account from claiming the
  domain.
- [ ] **Swap the records in Cloudflare.** Delete the four Squarespace `A`
  records and the `www` CNAME, then add:

  | Type | Name | Content | Proxy |
  |---|---|---|---|
  | A | `@` | 185.199.108.153 | DNS only |
  | A | `@` | 185.199.109.153 | DNS only |
  | A | `@` | 185.199.110.153 | DNS only |
  | A | `@` | 185.199.111.153 | DNS only |
  | AAAA | `@` | 2606:50c0:8000::153 | DNS only |
  | AAAA | `@` | 2606:50c0:8001::153 | DNS only |
  | AAAA | `@` | 2606:50c0:8002::153 | DNS only |
  | AAAA | `@` | 2606:50c0:8003::153 | DNS only |
  | CNAME | `www` | le10726433.github.io | DNS only |

- [ ] **Custom domain on the repo** (Claude does this):
  `gh api -X PUT repos/le10726433/mjzle-site/pages -f cname=mjzle.com`,
  then **rerun the deploy** (`gh workflow run pages.yml`). The site in place
  until then was built for the preview address, so its links and styles break
  on mjzle.com.
- [ ] **Wait for the certificate.** Usually minutes, occasionally an hour or
  two. Until then, visitors may see a certificate warning. Then turn on
  *Enforce HTTPS* (repo Settings → Pages, or Claude via the API).
- [ ] **Check.** `python tools/check_live.py` exits 0.

## Stage C: move the domain and cancel Squarespace

- [ ] **Unlock and get the code.** Squarespace → Domains → mjzle.com → turn
  off the transfer lock, and request the authorization (EPP) code.
- [ ] **Transfer.** Cloudflare → Domain Registration → Transfer Domains →
  mjzle.com → enter the code → pay (about $10.50, which adds a year to the
  registration) → approve the confirmation email. DNS is already on
  Cloudflare, so the site doesn't blink.
- [ ] **Confirm.** The registrar shows as Cloudflare once the transfer
  completes (up to 5 days, often less). Run `check_live.py` again.
- [ ] **Hidden links.** Before cancelling, look in Squarespace for links
  that aren't in the menu: Settings → Advanced → URL Mappings, any
  disabled or unlinked pages, and uploaded files under `/s/…`. Tell Claude
  about any you find, so they get a page or redirect.
- [ ] **Cancel** the Squarespace website subscription.

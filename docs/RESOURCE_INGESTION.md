# Career-resource ingestion (review only)

From the repository root, use the backend Python environment (beautifulsoup4 is required):

```sh
.venv/bin/python scripts/build_resources.py --output /tmp/compass-resources.json
.venv/bin/python scripts/build_resources.py --source CPD-02 --output /tmp/compass-cpd-resources.json
.venv/bin/python tests/test_build_resources.py
```

Reads only `Career resource` rows in `docs/SOURCE_REGISTRY.csv`. Current adapters support DDS-13 (career pathways), DDS-14 (networking/experiential resources) and CPD-02 (policies and guidelines). Produces one resource candidate per registered page. It retains related links without fetching them: no Handshake sign-in, job scraping, embedded videos or recursive crawling.

Candidates use `career_resource`, not `career_event`. Dates stay null and there is no claim of a current vacancy. The summary/excerpt is the first substantive original paragraph. The report retains main content and related links as evidence, excludes navigation, and leaves tags/audience empty for later curation. Page selectors fail visibly if the expected content is missing.

Stable IDs use Registry IDs; existing resource records are matched by ID or normalized source URL. Existing IDs, tags, audience and verification dates are preserved; multiple matches require manual resolution. Change detection includes the main text and links, not navigation or fetch timestamps. Previously unrecorded evidence will cause a one-time changed candidate. Errors never delete or overwrite existing records.

Every candidate is unpublished and requires review. `last_fetched_at` records collection time; it never updates `last_verified_at`. This script reads the repository catalog for comparison and does not access Supabase. Outputs must be JSON files outside the repository. Do not give this report to the Supabase loader: publication must merge approved records into the complete catalog via the existing DATA_GUIDE workflow. Human review, publishing and scheduling are outside this script.

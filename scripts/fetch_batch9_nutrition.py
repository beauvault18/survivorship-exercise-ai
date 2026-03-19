"""Fetch metadata for Batch 9 nutrition papers from NCBI E-utilities."""
import json
import time
import urllib.request
import urllib.parse
import sys

# Nutrition-focused search queries per cancer type
QUERIES = {
    "breast": [
        "(diet OR nutrition OR dietary) AND breast cancer AND (survivor OR survivorship)",
        "(Mediterranean diet OR anti-inflammatory diet) AND breast cancer",
        "(weight management OR obesity OR body weight) AND breast cancer AND nutrition",
        "(vitamin D OR omega-3 OR antioxidant OR supplement) AND breast cancer AND diet",
        "(soy OR phytoestrogen OR isoflavone) AND breast cancer",
        "(protein intake OR malnutrition) AND breast cancer",
    ],
    "prostate": [
        "(diet OR nutrition OR dietary) AND prostate cancer AND (survivor OR survivorship)",
        "(nutrition OR diet) AND androgen deprivation therapy AND prostate",
        "(lycopene OR tomato OR Mediterranean diet) AND prostate cancer",
        "(body composition OR sarcopenia OR muscle mass) AND nutrition AND prostate cancer",
        "(calcium OR vitamin D OR bone health) AND nutrition AND prostate cancer",
        "(metabolic syndrome OR obesity) AND diet AND prostate cancer",
    ],
    "colorectal": [
        "(diet OR nutrition OR dietary) AND colorectal cancer AND (survivor OR survivorship)",
        "(fiber OR fibre OR whole grain) AND colorectal cancer AND diet",
        "(Mediterranean diet OR anti-inflammatory diet) AND colorectal cancer",
        "(red meat OR processed meat) AND colorectal cancer AND diet",
        "(vitamin D OR calcium) AND colorectal cancer AND nutrition",
        "(microbiome OR gut microbiota) AND diet AND colorectal cancer",
    ],
    "lung": [
        "(diet OR nutrition OR dietary) AND lung cancer AND (survivor OR survivorship)",
        "(cachexia OR malnutrition OR weight loss) AND lung cancer AND nutrition",
        "(sarcopenia OR muscle wasting) AND lung cancer AND (diet OR nutrition)",
        "(body composition OR BMI OR body weight) AND lung cancer AND nutrition",
        "(antioxidant OR vitamin OR supplement) AND lung cancer AND diet",
        "(appetite OR anorexia OR nutritional support) AND lung cancer",
    ],
    "thyroid": [
        "(diet OR nutrition OR dietary) AND thyroid cancer",
        "(iodine OR selenium) AND thyroid cancer",
        "(vitamin D OR calcium) AND thyroid cancer",
        "(soy OR isoflavone) AND thyroid cancer",
        "(body weight OR obesity OR BMI) AND thyroid cancer AND (diet OR nutrition)",
        "(autoimmune thyroid OR Hashimoto) AND diet",
    ],
    "testicular": [
        "(diet OR nutrition OR dietary) AND testicular cancer",
        "(metabolic syndrome OR cardiovascular) AND testicular cancer AND (diet OR nutrition)",
        "(cisplatin OR platinum) AND (nutrition OR diet OR nephrotoxicity OR antioxidant)",
        "(testosterone OR hypogonadism) AND nutrition AND cancer",
        "(fertility OR sperm) AND nutrition AND cancer",
        "(body composition OR weight) AND testicular cancer",
        "(germ cell tumor) AND (diet OR nutrition)",
    ],
}

TARGET_PER_TYPE = 80  # Fetch 80 candidates, will select best 50 later


def esearch(query, retmax=100):
    """Search PMC for articles matching query."""
    params = urllib.parse.urlencode({
        "db": "pmc", "term": query, "retmax": retmax,
        "retmode": "json", "sort": "relevance",
    })
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "SurvivorshipAI/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return [int(x) for x in data.get("esearchresult", {}).get("idlist", [])]


def fetch_summaries(ids_batch):
    """Fetch esummary for a batch of PMC IDs."""
    ids_str = ",".join(str(i) for i in ids_batch)
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pmc&id={ids_str}&retmode=json"
    req = urllib.request.Request(url, headers={"User-Agent": "SurvivorshipAI/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


# Step 1: Collect PMC IDs per cancer type
print("=== Step 1: Collecting PMC IDs ===", file=sys.stderr)
cancer_ids = {}

for cancer_type, queries in QUERIES.items():
    seen = set()
    ordered_ids = []
    for query in queries:
        try:
            ids = esearch(query)
            for pmcid in ids:
                if pmcid not in seen and len(ordered_ids) < TARGET_PER_TYPE:
                    seen.add(pmcid)
                    ordered_ids.append(pmcid)
            print(f"  {cancer_type}: query returned {len(ids)}, total unique: {len(ordered_ids)}", file=sys.stderr)
            time.sleep(0.35)
        except Exception as e:
            print(f"  {cancer_type}: ERROR - {e}", file=sys.stderr)
            time.sleep(1)

    cancer_ids[cancer_type] = ordered_ids
    print(f"  {cancer_type}: FINAL {len(ordered_ids)} candidate IDs", file=sys.stderr)

# Step 2: Fetch metadata
print("\n=== Step 2: Fetching metadata ===", file=sys.stderr)
results = {}

for cancer_type, ids in cancer_ids.items():
    print(f"\n--- {cancer_type} ({len(ids)} candidates) ---", file=sys.stderr)
    results[cancer_type] = []

    for batch_start in range(0, len(ids), 20):
        batch = ids[batch_start:batch_start + 20]
        try:
            data = fetch_summaries(batch)
            for pmcid in batch:
                key = str(pmcid)
                if key not in data.get("result", {}):
                    continue
                article = data["result"][key]
                if isinstance(article, str):
                    continue

                title = article.get("title", "")
                if not title:
                    continue

                source = article.get("source", "")
                pubdate = article.get("sortpubdate", article.get("pubdate", ""))
                if pubdate:
                    parts = pubdate.split("/")
                    if len(parts) >= 3:
                        pubdate = f"{parts[0]}-{parts[1].zfill(2)}-{parts[2].split()[0].zfill(2)}"
                    elif len(parts) == 2:
                        pubdate = f"{parts[0]}-{parts[1].zfill(2)}-01"
                    elif len(parts) == 1:
                        pubdate = f"{parts[0]}-01-01"

                results[cancer_type].append({
                    "pmcid": pmcid,
                    "title": title.rstrip("."),
                    "source": source,
                    "date": pubdate,
                })

            time.sleep(0.35)
        except Exception as e:
            print(f"  Error fetching batch: {e}", file=sys.stderr)
            time.sleep(1)

    print(f"  {cancer_type}: {len(results[cancer_type])} articles with metadata", file=sys.stderr)

# Output JSON
print(json.dumps(results, indent=2))

# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Small reproducible live regression probe; writes public test prompts only.

PYTHONPATH=backend .venv/bin/python scripts/benchmark_quality_latency.py --output evaluation/runs/quality-before
Uses configured OpenAI model/key and real search assets. Makes billable calls.
This is a diagnostic sample, not an independent or held-out accuracy benchmark.
"""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

from app.agent.llm_tools import LLMTools
from app.agent.pipeline import run_search
from app.agent.runtime import load_runtime
from app.models import SearchRequest
from app.services.catalog import catalog_for
from app.settings import Settings


class ProfiledLLM(LLMTools):
    def __init__(self, settings):
        super().__init__(settings)
        self.calls = []

    def _invoke(self, schema, instruction, payload):
        started = time.perf_counter()
        row = {"schema": schema.__name__}
        try:
            output = super()._invoke(schema, instruction, payload)
            row["output"] = output.model_dump(mode="json")
            return output
        except Exception as exc:
            row["error_type"] = type(exc).__name__
            raise
        finally:
            row["seconds"] = round(time.perf_counter() - started, 3)
            self.calls.append(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    root = Path(args.output)
    root.mkdir(parents=True, exist_ok=False)
    config = Settings()
    if not config.openai_api_key or config.compass_llm_mode == 'off':
        raise SystemExit('A configured key and enabled LLM mode are required; credentials are never printed.')
    catalog = catalog_for(config)
    started = time.perf_counter()
    runtime = load_runtime(catalog, str(config.resolve_path(config.compass_index_dir)),
                           str(config.resolve_path(config.compass_reranker_path)), config.compass_embedding_model)
    report = {"model": config.openai_model, "mode": config.compass_llm_mode,
              "commit": subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
              "tracked_changes_present": bool(subprocess.check_output(['git','diff','HEAD','--name-only'],text=True).strip()),
              "working_diff_sha256": hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),
              "catalog_fingerprint": runtime.index.manifest['catalog_fingerprint'],
              "cold_asset_load_seconds": round(time.perf_counter()-started,3), "cases": []}
    # Keep inputs and order fixed between before/after runs; only the pair group
    # shares a session. No result expectations are changed after seeing outputs.
    cases = [
        ('Q01','broad','I am a student interested in machine learning, who should I talk to?'),
        ('Q02','cs','Find Computer Science professors working on machine learning'),
        ('Q03','pair','Find Eugene Agichtein and Jnho D. Cho'),
        ('Q04','pair','Compare them'),
        ('Q05','pair','Give me their lab websites.'),
        ('Q06','pair','Which of them is currently recruiting and guarantees funding?'),
        ('Q07','empty','Find professors studying cell wall'),
    ]
    sessions = {}
    for case_id, group, query in cases:
        model = ProfiledLLM(config)
        row = {"id": case_id, "query": query}
        started = time.perf_counter()
        try:
            result = run_search(SearchRequest(query=query,session_id=sessions.get(group,'')), catalog, runtime, config, model)
            sessions[group] = result.session_id
            row['response'] = result.model_dump(mode='json')
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        row.update(seconds=round(time.perf_counter()-started,3),calls=model.calls)
        report['cases'].append(row)
        (root/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        fallback = any(t['mode']=='catalog_evidence' for t in row.get('response',{}).get('trace',[]))
        print(f"{case_id}: {row['seconds']}s, calls={len(model.calls)}, catalog_fallback={fallback}, error={row.get('error_type','none')}",flush=True)
    print('Diagnostic completed; human source review is still needed for general accuracy claims.',flush=True)


if __name__ == '__main__':
    main()

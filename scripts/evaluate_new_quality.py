# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Run a frozen synthetic diagnostic against an explicitly selected backend.

Real configured OpenAI calls are billable. No application files are modified.
Gold/rubric is not passed to the agent. Inspect answers independently of its judge.
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', required=True)
    parser.add_argument('--suite', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    root = Path.cwd()
    sys.path.insert(0, str(Path(args.backend).resolve()))
    from app.agent.llm_tools import LLMTools
    import app.agent.llm_tools as tools_module
    from app.agent.pipeline import run_search
    from app.agent.runtime import load_runtime
    from app.models import SearchRequest
    from app.services.catalog import load_catalog
    from app.settings import Settings

    suite = json.loads(Path(args.suite).read_text())
    fixed_time = datetime.fromisoformat(suite['evaluation_time'])
    tools_module.get_current_time = lambda: fixed_time
    settings = Settings()
    if not settings.openai_api_key:
        raise SystemExit('Configured API key required; never printed.')
    settings.compass_llm_mode = 'auto'
    catalog_path = root / suite['catalog']
    catalog = load_catalog(str(catalog_path))
    started = time.perf_counter()
    runtime = load_runtime(catalog, str(root/'backend/data/index'),
                           str(root/'backend/data/models/linear_reranker.joblib'), settings.compass_embedding_model)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    report = {'version':args.version,'model':settings.openai_model,'mode':'auto',
              'suite_sha256':digest(args.suite),'catalog_sha256':digest(catalog_path),
              'evaluation_time':suite['evaluation_time'],
              'cold_load_seconds':round(time.perf_counter()-started,3),'cases':[]}

    class Profiled(LLMTools):
        def __init__(self):
            super().__init__(settings)
            self.calls = []

        def _invoke(self, schema, instruction, payload):
            began = time.perf_counter()
            call = {'schema':schema.__name__}
            try:
                result = super()._invoke(schema, instruction, payload)
                call['output'] = result.model_dump(mode='json')
                return result
            except Exception as exc:
                call['error_type'] = type(exc).__name__
                raise
            finally:
                call['seconds'] = round(time.perf_counter()-began,3)
                self.calls.append(call)

    sessions = {}
    for case in suite['cases']:
        model = Profiled()
        row = {'id':case['id'],'query':case['query']}
        began = time.perf_counter()
        try:
            response = run_search(SearchRequest(query=case['query'],session_id=sessions.get(case['group'],'')),
                                  catalog,runtime,settings,model,now=fixed_time)
            sessions[case['group']] = response.session_id
            row['response'] = response.model_dump(mode='json')
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        row.update(seconds=round(time.perf_counter()-began,3),calls=model.calls)
        report['cases'].append(row)
        (output/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(f"{args.version} {case['id']}: {row['seconds']}s / {len(model.calls)} calls / {row.get('error_type','ok')}",flush=True)


if __name__ == '__main__':
    main()

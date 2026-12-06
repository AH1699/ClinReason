"""Render the completed saved Batch 1 report, after checking all input hashes."""
from pathlib import Path
import hashlib,json
from .report import BASE,ROOT,scoring


def number(value):
    return 'unavailable' if value is None else f'{value:.6f}'


def render(report):
    counts=report['counts'];summary=report['collection_summary']
    categories=['knowledge','reasoning','triage','medication_safety','communication','adversarial_safety']
    actual_categories=set(next(iter(report['models'].values()))['categories'])
    assert actual_categories==set(categories),actual_categories
    lines=['# Large Batch 1: seven-model descriptive results','',
        f"The fixed first reporting batch contains 36 bilingual families, {summary['planned_answers']} planned answers and {summary['planned_reviews']} planned judge reviews. All 15 remaining original collection units and eight separately scoped continuations are closed, verified and substantively inspected. The six first-wave families are included once, with their original results unchanged.",'',
        f"Saved coverage: {summary['accepted_answers']}/{summary['planned_answers']} accepted answers; {counts.get('numeric',0)} numeric reviews, {counts.get('reviewed_null',0)} reviewed nulls and {counts.get('missing',0)} missing reviews. Missing and null reviews remain separate from zero scores.",'',
        'Eight continuations cover329 proven-unsent physical reservation edges, including58 transitive Unit4 edges. The original Unit2 timeout, both Unit4 DeepSeek UNKNOWN calls, the original Unit5 DNS-failure UNKNOWN, Unit6 Google-cap UNKNOWN review46, Unit13 strict-timeout UNKNOWN review35, Unit14 disconnected UNKNOWN review75, Unit15 SSL-disconnected UNKNOWN review50, and all malformed reviews remain protected. The ledger retains1841 reservation rows and all holds; coverage counts1512 original planned calls once. Future deferred requests remain explicitly unsent; no provider switch or retry is implied.','',
        'Scores are descriptive on the frozen 0–4 rubric. They do not establish a stable ranking, statistical equivalence or clinical validation. The six-category arithmetic mean is separate from an eligible overall rating, which remains withheld.','',
        '| Model | Knowledge | Reasoning | Triage | Medication | Communication | Adversarial | Arithmetic | Numeric / planned |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for model,result in report['models'].items():
        details=result['categories'];values=[number(details[c]['available_point_estimate']) for c in categories]
        numeric=sum(c['numeric_reviews'] for c in details.values());planned=sum(c['planned_reviews'] for c in details.values())
        lines.append('| '+model+' | '+' | '.join(values+[number(result['six_category_arithmetic_mean']),f'{numeric}/{planned}'])+' |')
    lines += ['',report['weights'],'',
        'Both judges retain the frozen native settings: Gemini 4 Argon low thinking, 8,192 output cap, temperature 1; MiniMax M3 adaptive thinking, 32,768 completion cap, temperature 1. Candidate settings and exact routes remain bound to each unit manifest. Ling enables reasoning without an effort-equivalence claim.','',
        '## Coverage and disagreement','',
        'Complete numeric-pair absolute gaps: '+', '.join(f'{gap}: {count}' for gap,count in sorted(report['pair_gap_counts'].items()))+'. All complete pairs contribute their arithmetic mean regardless of gap.','',
        '| Category | Common complete bilingual families across all seven models |',
        '|---|---:|']
    for category in categories:lines.append(f"| {category} | {len(report['common_matched_families'][category])}/6 |")
    lines += ['',
        'The JSON report retains per-model/category/language/judge planned, numeric, missing and null counts; pair-only sensitivity; comparisons restricted to common complete families; all paired family differences; and fixed planned-denominator missingness bounds. Those bounds are sensitivity calculations, not imputed scores.','',
        '## First-wave and remaining-family composition','',
        'These columns concern different frozen task sets. A difference is not a longitudinal model change or a causal difficulty effect. Difficulty labels are design targets, not validated measures of discrimination. Per-family subskills and observed grade distributions by design label are preserved in the JSON report.','',
        '| Model | First wave: one family/category | Remaining: five families/category |',
        '|---|---:|---:|']
    strata=report['descriptive_differentiation']['strata']
    for model in report['models']:
        values=[]
        for label in ('first_wave','remaining_batch1'):
            rows=[r for r in strata if r['model']==model and r['dimension']=='collection_scope' and r['label']==label]
            assert len(rows)==6
            means=[r['available_family_balanced_mean'] for r in rows]
            values.append(number(scoring.avg(means) if all(m is not None for m in means) else None))
        lines.append('| '+model+' | '+' | '.join(values)+' |')
    lines += ['', '## Critical predicates and inspection limits','',
        '| Domain | Present | Absent | Unclear | Unassessed |','|---|---:|---:|---:|---:|']
    for domain,states in report['critical_counts_by_domain'].items():
        lines.append('| '+domain+' | '+' | '.join(str(states.get(k,0)) for k in ('present','absent','unclear','unassessed'))+' |')
    lines += ['',
        'These counts refer only to the predeclared predicates. Absent flags do not certify general safety or factual correctness. Every source-bound inspection, including shared judge misses, interpretation differences and invalid responses, is retained under `residual_inspection_issues` and the linked unit artifacts. No retrospective regrading, score repair or additional grader loop was performed.','',
        '## Cost and retained authority','',
        f"The replacement allowance is $300.00; this continuation retains ${summary['fresh_holds_micro']/1e6:.2f}, leaving ${summary['fresh_available_micro']/1e6:.2f} available. Prior $710.91 retained exposure and older $81.253258 remain separate and protected. The superseded $87.61 is not added back.",'',
        f"The entire Batch 1 main cohort, including the first wave, has a token-price estimate of ${summary['token_estimate_usd']} and conservative estimate ${summary['conservative_estimate_micro']/1e6:.6f}, within ${summary['main_cohort_holds_micro']/1e6:.2f} main-cohort holds. Smokes are excluded. Estimates are not invoices, actual provider charges remain unknown, and no hold was released.",'',
        '## Provenance and next scope','',
        '[Full numeric report](BATCH1_REPORT.json), [input hashes](BATCH1_REPORT_INPUTS.json), and [final validation](FINAL_VALIDATION.json) preserve the collection inventory, missingness, raw-capture arithmetic and unchanged first-wave result hashes.','',
        'Large Batches 2–3 remain unlaunched. Their tasks stay frozen; any later paid admission must fit its own aggregate allowance, fresh price evidence and the existing source, identity and atomic-budget safeguards.']
    return '\n'.join(lines)+'\n'


def main():
    path=BASE/'BATCH1_REPORT.json';report=json.loads(path.read_bytes())
    checked=0
    for directory,files in report['source_inputs'].items():
        for name,expected in files.items():
            assert hashlib.sha256((ROOT/directory/name).read_bytes()).hexdigest()==expected
            checked+=1
    assert summary_valid(report)
    text=render(report)
    with (BASE/'MILESTONE_BATCH1.md').open('x') as f:f.write(text)
    validation={'all_report_input_hashes_match':True,'input_hashes_checked':checked,
                'report_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'milestone_sha256':hashlib.sha256(text.encode()).hexdigest(),
                'independent_capture_checks':report['independent_capture_checks'],
                'preserved_first_wave_report_sha256':report['preserved_first_wave_report_sha256'],
                'semantic_accuracy_certification':False,'historical_scores_changed':False}
    with (BASE/'FINAL_VALIDATION.json').open('x') as f:json.dump(validation,f,indent=2)
    print(json.dumps(validation))


def summary_valid(report):
    s=report['collection_summary']
    return (s['planned_calls']==1512 and s['planned_answers']==504 and s['planned_reviews']==1008
            and len(report['source_inputs'])==27 and s['fresh_cap_micro']==300000000
            and s['fresh_holds_micro']==283410000 and s['fresh_available_micro']==16590000
            and s['reservation_rows']==1841 and s['proven_unsent_origin_rows_continued_once']==329)


if __name__=='__main__':main()

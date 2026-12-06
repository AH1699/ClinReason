"""Offline API-shaped example. Fabricated envelopes, no sender or scoring study."""
import json
from pathlib import Path

from benchmark.partner_beta import semantic_quote_provider_v3 as codec

ROOT = Path(__file__).resolve().parents[1]


def build():
    example = json.loads((ROOT/'data/proposals/semantic_quote_contract_v2_example.json').read_text())
    item, proposal, reviewer = example['input'], example['proposed_output'], example['reviewer_id']
    cases = []
    for provider, models in codec.MODELS.items():
        for model in models:
            request = codec.compose(item, reviewer, provider, model, mode='schema' if provider == 'google' else 'prompt_only')
            text = codec.encoded(proposal).decode()
            if provider == 'google':
                response = {'model': model, 'status': 'completed',
                            'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}],
                            'usage': {'total_input_tokens': 10, 'total_output_tokens': 20, 'total_thought_tokens': 5, 'total_tokens': 35}}
            else:
                response = {'model': model, 'object': 'chat.completion',
                            'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}],
                            'usage': {'prompt_tokens': 10, 'completion_tokens': 25, 'total_tokens': 35}}
            decoded = codec.decode(request, item, reviewer, 200, codec.encoded(response))
            cases.append({'provider': provider, 'model': model, 'request': request,
                          'fabricated_response': response, 'decoded': decoded})
    return {'version': codec.VERSION, 'fixture_kind': 'inert_software_composition_not_clinical_gold_or_provider_result',
            'input': item, 'proposal': proposal, 'cases': cases, 'provider_calls': 0,
            'usage_values_fabricated': True, 'new_spending_usd': '0.000000',
            'historical_scores_changed': False, 'adopted': False}


def main():
    value = build()
    print(json.dumps({'version': value['version'], 'fixture_kind': value['fixture_kind'],
        'provider_calls': 0, 'usage_values_fabricated': True,
        'cases': [{'provider': r['provider'], 'model': r['model'], 'mode': r['request']['mode'],
                   'state': r['decoded']['state'], 'observations': r['decoded']['observation_states'],
                   'canonical_score': None, 'category_score': None} for r in value['cases']]}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

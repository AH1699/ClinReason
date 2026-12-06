"""Print a saved-answer compatibility summary. Never send or score a request."""
import json
from benchmark.partner_beta import m3_import_compatibility_v1 as m


def render(value):
    return json.dumps(m.summary(value), ensure_ascii=False, indent=2) + '\n'


def main():
    print(render(m.build()), end='')


if __name__ == '__main__':
    main()

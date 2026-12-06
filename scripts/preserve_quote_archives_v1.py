"""One-time byte-preserving copy of six independently pinned inert archives.

No enrollment, credentials, database writes or provider activity. The copies
retain their original provenance; they do not recreate filesystem identity.
"""
import json
from benchmark.partner_beta import quote_saved_readout_v1 as reader


def main():
    proof=reader.receipt(); copies={}; origins={}
    if reader.COPY_ROOT.exists():raise ValueError('Preserve existing durable copy')
    output=reader.ROOT/'data/audit/quote_saved_readout_v1_copy.json'
    if output.exists():raise ValueError('Preserve existing copy receipt')
    # Check ALL source evidence before writing any copy. No arbitrary input path.
    for scenario in reader.SCENARIOS:
        files=reader.expected_files(scenario,proof)
        blobs={n:reader.checked(path,digest) for n,(path,digest) in files.items()}
        origin=reader.parsed(blobs['closed.json'])
        original_registration=files['closed.json'][0].parent/'registration.json'
        raw=reader.checked(original_registration,origin['registration_sha256'])
        reader.require(raw==blobs['registration.json'],'Original registrations differ')
        reader.require(origin['artifact_sha256']=={n:reader.sha(b) for n,b in blobs.items() if n!='closed.json'},
                       'Original closure/archive mismatch')
        copies[scenario]={**blobs,'origin-registration.json':raw}
        origins[scenario]={**{n:str(path) for n,(path,_) in files.items()},
                           'origin-registration.json':str(original_registration)}
    reader.COPY_ROOT.mkdir()
    for scenario,blobs in copies.items():
        folder=reader.COPY_ROOT/scenario;folder.mkdir()
        for name,raw in blobs.items():
            with (folder/name).open('xb') as stream:stream.write(raw)
    for scenario in reader.SCENARIOS:reader.authenticate(scenario)
    value={'version':'quote-saved-readout-copy-v1','independent_receipt':reader.RECEIPT,
           'independent_receipt_sha256':reader.RECEIPT_SHA,
           'not_a_trust_root':True,'not_runtime_registration':True,'originals_unchanged':True,
           'fixture_only':True,'provider_calls':0,
           'copies':{s:{n:{'original_path':origins[s][n],'sha256':reader.sha(raw)} for n,raw in b.items()}
                     for s,b in copies.items()}}
    with output.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.write('\n')
    print(json.dumps({'copies':sum(map(len,copies.values())),'receipt':str(output),'provider_calls':0}))


if __name__=='__main__':main()

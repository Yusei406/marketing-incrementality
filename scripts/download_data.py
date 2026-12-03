#!/usr/bin/env python3
"""Download original bytes with strict SHA-256 verification; no data redistribution."""
import argparse
import gzip
import hashlib
import io
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from incrementality.data import write_json

NAME = 'Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv'
URLS = [f'https://www.minethatdata.com/{NAME}', f'http://www.minethatdata.com/{NAME}']
MIRROR = 'https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz'
EXPECTED = '0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece'
MIRROR_HASH = 'bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f'


def original_bytes_from_mirror():
    """Recover the exact pinned original CSV bytes, including CRLF and decimals."""
    import pandas as pd
    with urllib.request.urlopen(MIRROR, timeout=60) as response:
        compressed = response.read()
    if hashlib.sha256(compressed).hexdigest() != MIRROR_HASH:
        raise ValueError('Mirror checksum changed')
    frame = pd.read_csv(io.BytesIO(gzip.decompress(compressed)))
    data = frame.to_csv(index=False, lineterminator='\r\n',
        float_format=lambda x: f'{x:.2f}'.rstrip('0').rstrip('.')).encode()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError('Canonicalized mirror does not reproduce the exact original bytes')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-mirror', action='store_true')
    args = parser.parse_args()
    path = ROOT / 'data/raw/hillstrom.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = ROOT / 'outputs/tables/download_manifest.json'
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED and metadata.exists():
        print('Verified existing original file and retained acquisition manifest.')
    else:
        errors = []
        for url in URLS:
            try:
                with urllib.request.urlopen(url, timeout=60) as response:
                    data = response.read()
                    resolved_url = response.url
                if hashlib.sha256(data).hexdigest() != EXPECTED:
                    raise ValueError('SHA-256 mismatch; refusing a changed input')
                path.write_bytes(data)
                write_json(metadata, {'retrieved_at_utc': datetime.now(timezone.utc).isoformat(),
                    'source_url': url, 'resolved_url': resolved_url, 'source_filename': NAME,
                    'local_filename': path.name, 'bytes': len(data), 'sha256': EXPECTED,
                    'failed_attempts': errors})
                print(f'Original downloaded and verified: {len(data):,} bytes')
                break
            except Exception as exc:
                errors.append({'url': url, 'error': str(exc)})
        else:
            data = original_bytes_from_mirror()
            path.write_bytes(data)
            write_json(metadata, {'retrieved_at_utc': datetime.now(timezone.utc).isoformat(),
                'source_url': MIRROR, 'resolved_url': MIRROR,
                'source_filename': 'hillstorm_no_indices.csv.gz',
                'local_filename': path.name, 'bytes': len(data), 'sha256': EXPECTED,
                'failed_attempts': errors, 'transformation': 'CSV canonicalization to exact original bytes; SHA-256 verified',
                'mirror_gzip_sha256': MIRROR_HASH})
            print('Original unavailable; recovered exact pinned original bytes from the verified library mirror.')
    if args.verify_mirror:
        import pandas as pd
        with urllib.request.urlopen(MIRROR, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != MIRROR_HASH:
            raise ValueError('Mirror checksum changed')
        mirror = pd.read_csv(io.BytesIO(gzip.decompress(data)))
        original = pd.read_csv(path)
        pd.testing.assert_frame_equal(original, mirror, check_exact=True)
        result = json.loads(metadata.read_text())
        result['mirror_check'] = {'url': MIRROR, 'sha256_gzip': MIRROR_HASH,
                                  'same_values_and_row_order': True, 'bytes': len(data)}
        write_json(metadata, result)
        print('scikit-uplift mirror: all values, types, and row order match.')


if __name__ == '__main__':
    main()

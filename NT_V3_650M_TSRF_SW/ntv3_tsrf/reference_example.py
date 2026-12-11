"""Run the two records in the bundled, digest-verified FASTA or FASTQ reference."""

import json
import subprocess
import sys
from pathlib import Path

from . import __version__
from .api import _predict
from .common import ROOT, offline_environment, read_json, sha256


REFERENCE_SHA256 = '4472479b42969d512843612cf79d857486cc34ebd76ef718e355084d21892eee'


def run_example(input_format, output, model_dir=None, device='cuda', encoder_python=None):
    if input_format not in ('fasta', 'fastq') or device not in ('cuda', 'cpu'):
        raise ValueError('Choose fasta or fastq and cuda or cpu')
    reference = ROOT / 'examples/expected_outputs/raw_cpu.json'
    source = ROOT / 'examples' / ('sample.' + input_format)
    if sha256(reference) != REFERENCE_SHA256 or sha256(source) != read_json(reference)['input_sha256'][input_format]:
        raise ValueError('Bundled example differs from the frozen reference')
    # Use the same interpreter and device visibility for the probe and the encoder.
    executable = str(Path(encoder_python).absolute()) if encoder_python else sys.executable
    probe = (
        "import json, torch, ntv3_tsrf; "
        "print(json.dumps([ntv3_tsrf.__version__, torch.__version__, torch.cuda.is_available()]))"
    )
    check = subprocess.run([executable, '-I', '-B', '-c', probe], capture_output=True, text=True,
                           env=offline_environment(device))
    if check.returncode:
        raise ValueError('Encoder environment could not start: ' + check.stderr.strip()[-600:])
    version, torch_build, cuda_available = json.loads(check.stdout)
    if version != __version__:
        raise ValueError(f'Encoder package {version} does not match installed package {__version__}')
    if device == 'cuda' and not cuda_available:
        raise ValueError(f'CUDA unavailable to encoder PyTorch {torch_build}. '
                         'Select a CUDA encoder environment or explicitly rerun with --device cpu.')
    return _predict(input=source, output=output, model_dir=model_dir, device=device,
                    embedding_python=executable if encoder_python else None, entry_point='cli',
                    reference_gpu_fp32=(device == 'cuda'), allow_encoder_drift=True,
                    progress=lambda msg: print(msg, file=sys.stderr, flush=True))

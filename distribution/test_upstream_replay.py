"""Hand-calculated miniature cases for the public upstream replay commands."""

import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent / 'provenance/replay'
SAMPLE = json.loads((HERE / 'fixtures/upstream-replay.json').read_bytes())
SOURCE_FIELDS = (
    'record_id record_type split plasmid_id sequence_length source_status source_gi source_ref '
    'metasim_read_id source_segments source_strands source_batch_id source_fna raw_metasim_header '
    'n_count ambiguous_replaced_count original_header original_length_bp original_sequence_sha256'
).split()


def table(path, fields, rows):
    opener = gzip.open if path.suffix == '.gz' else open
    fields = fields.split() if isinstance(fields, str) else fields
    with opener(path, 'wt', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fields, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli(script, *args):
    return subprocess.run([sys.executable, '-B', str(REPLAY / script), *map(str, args)],
                          capture_output=True, text=True)


class UpstreamReplayTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_unique_replicons_support_thresholds_and_subtype_merges(self):
        inputs, expected = [], {}
        for group, (count, raw, result) in enumerate(SAMPLE['counts']):
            inputs.extend({'record_id': f'p{group}-{i}', 'raw_rep_types': raw} for i in range(count))
            expected.update(result)
        source, output = self.root / 'representatives.tsv', self.root / 'policy.tsv'
        table(source, 'record_id raw_rep_types', inputs)
        result = cli('derive_rules.py', source, output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({r['raw_subtype']: [int(r['major_plasmids']), int(r['subtype_plasmids']), r['final_label']]
                          for r in rows(output)}, expected)
        original = output.read_bytes()
        self.assertNotEqual(cli('derive_rules.py', source, output).returncode, 0)
        self.assertEqual(output.read_bytes(), original)
        table(source, 'record_id raw_rep_types', inputs + [inputs[0]])
        self.assertIn('duplicate representative', cli('derive_rules.py', source, self.root / 'new.tsv').stderr)

    def prepare_cohort(self):
        dirs = {name: self.root / name for name in ('frozen', 'controls', 'genbank', 'skani', 'mob', 'assembled',
                                                    'output', 'comparison')}
        for path in dirs.values():
            path.mkdir()
        frozen, controls = dirs['frozen'], dirs['controls']
        cohort = SAMPLE['cohort']
        table(frozen / 'labels.tsv.gz', 'label', [{'label': v} for v in ('IncHI1', 'No_Inc')])
        table(frozen / 'representatives.tsv.gz', 'record_id raw_rep_types inc_subtypes final_labels cv_fold',
              [dict(record_id=p['parent'], raw_rep_types=p['raw'], inc_subtypes=p['raw'],
                    final_labels=p['label'], cv_fold=p['old_fold']) for p in cohort])
        typing = [dict(record_id=p['parent'], raw_rep_types=p['raw'], inc_type=p['raw'] or 'No_Inc') for p in cohort]
        table(dirs['mob'] / 'typing.tsv', 'record_id raw_rep_types inc_type', typing)
        table(controls / 'rc2-typing.tsv.gz', 'record_id inc_type final_labels',
              [dict(record_id=p['parent'], inc_type=p['raw'] or 'No_Inc', final_labels=p['label']) for p in cohort])
        table(controls / 'catalog.tsv.gz', 'Assembly Accession|Assembly Release Date'.split('|'),
              [{'Assembly Accession': p['parent'], 'Assembly Release Date': p['date']} for p in cohort])
        table(controls / 'source_records.tsv.gz', 'assembly_accession seq_id seq_length sequence_sha256 member_sha256',
              [dict(assembly_accession=p['parent'], seq_id=p['parent'], seq_length=2,
                    sequence_sha256=hashlib.sha256(p['bases'].encode()).hexdigest(), member_sha256='1' * 64)
               for p in cohort])
        table(dirs['skani'] / 'clusters.tsv',
              'cluster_id cluster_size assembly_accession sequence_accession representative_assembly representative_accession is_representative',
              [dict(cluster_id=p['parent'], cluster_size=1, assembly_accession=p['parent'], sequence_accession=p['parent'],
                    representative_assembly=p['parent'], representative_accession=p['parent'], is_representative=1)
               for p in cohort])
        input_digests = {f'00_input/{s}.plasmids.ANI80_AF90.fa': k * 64 for s, k in [('train', 'a'), ('test', 'b')]}
        (controls / 'expected-inputs.json').write_text(json.dumps(input_digests))
        inputs_sha = 'c' * 64
        for stage, receipt in (
            ('genbank', {'records': 2, 'archive_sha256': inputs_sha}),
            ('skani', {'context': {'raw_archive_sha256': inputs_sha, 'program': 'd' * 64}, 'clusters': 2,
                       'clusters_sha256': digest(dirs['skani'] / 'clusters.tsv')}),
            ('mob', {'representatives': 2, 'context': {'program_sha256': 'e' * 64},
                     'input_fasta_sha256': list(input_digests.values()), 'output_sha256': digest(dirs['mob'] / 'typing.tsv')}),
        ):
            (dirs[stage] / 'complete.json').write_text(json.dumps(receipt))
        for p in cohort:
            split, parent = p['split'], p['parent']
            stage, stem = (('09_build_train_dataset_result', 'train.final_800k_plus_lt1000') if split == 'train'
                           else ('10_build_test_dataset_result', 'test.final_200k_plus_lt1000'))
            data = dirs['assembled'] / 'result' / stage / 'data'
            data.mkdir(parents=True)
            (data / (stem + '.fna')).write_text(f">{p['fragment']}\n{p['bases']}\n")
            metadata = dict(record_id=p['fragment'], record_type='fixture', split=split, plasmid_id=parent, sequence_length=2)
            table(data / (stem + '.metadata.tsv'), SOURCE_FIELDS, [metadata])
            table(frozen / (split + '_source_metadata.tsv.gz'), SOURCE_FIELDS, [metadata])
            row = dict(record_id=p['fragment'], split=split, row_index=0, record_type='fixture', parent_accession=parent,
                       assembly_accession=parent, cv_fold=p['fold'], source_batch_id='', source_segments='', source_strands='',
                       length_bp=2, sequence_sha256=hashlib.sha256(p['bases'].encode()).hexdigest(), final_labels=p['label'])
            table(frozen / (split + '_records.tsv.gz'), list(row), [row])
        return dirs

    def run_replay(self, dirs):
        return cli('reconcile_views.py', *(v for k, p in dirs.items() for v in ('--' + k, p)))

    def test_date_split_no_inc_fold_inheritance_and_receipt_mismatch(self):
        dirs = self.prepare_cohort()
        frozen = dirs['frozen']
        before = {p.name: digest(p) for p in frozen.iterdir()}
        result = self.run_replay(dirs)
        self.assertEqual(result.returncode, 0, result.stderr)
        parents = rows(dirs['output'] / 'representatives.tsv.gz')
        self.assertEqual([(p['final_labels'], p['split'], p['cv_fold']) for p in parents],
                         [('IncHI1', 'train', '4'), ('No_Inc', 'holdout', '')])
        for p in SAMPLE['cohort']:
            fragment, = rows(dirs['output'] / (p['split'] + '_records.tsv.gz'))
            self.assertEqual((fragment['record_id'], fragment['parent_accession'], fragment['cv_fold'], fragment['final_labels']),
                             (p['fragment'], p['parent'], p['fold'], p['label']))
        for bad_dir in (frozen, frozen / 'nested', frozen.parent):
            blocked = self.run_replay({**dirs, 'output': bad_dir})
            self.assertIn('outside the frozen view', blocked.stderr)
            direct = cli('compare_fragments.py', dirs['assembled'], frozen, bad_dir)
            self.assertIn('outside the frozen view', direct.stderr)
        with (dirs['mob'] / 'typing.tsv').open('a') as stream:
            stream.write('tampered\n')
        self.assertIn('differs from its completion receipt', self.run_replay(dirs).stderr)
        self.assertEqual({p.name: digest(p) for p in frozen.iterdir()}, before)

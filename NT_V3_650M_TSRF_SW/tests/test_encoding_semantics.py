"""Exercise the encoder's masking, last-layer pooling and strand average with real tensors."""

from types import SimpleNamespace
import unittest

import numpy as np
import torch

from ntv3_tsrf.checkpoints import Batch, FEATURE_WIDTH
from ntv3_tsrf.embedding import _encode_batch
from ntv3_tsrf.sequence_io import Record


class EncodingSemanticTests(unittest.TestCase):
    def setUp(self):
        self.records = [Record('first', 'AN', 'fasta'), Record('second', 'CGT', 'fasta')]
        self.batch = Batch('example', 4, (1, 0))
        self.sequences = []

    def tokenize(self, sequences, *, add_special_tokens, padding, return_tensors):
        self.assertEqual((add_special_tokens, padding, return_tensors), (False, False, 'pt'))
        self.sequences.append(sequences)
        codes = {'A': 1, 'C': 2, 'G': 3, 'T': 4, 'N': 9}
        return {'input_ids': torch.tensor([[codes[base] for base in seq] for seq in sequences])}

    def model(self, *, input_ids, output_hidden_states, output_attentions, return_dict):
        self.assertEqual((output_hidden_states, output_attentions, return_dict), (True, False, True))
        positions = torch.arange(1, input_ids.shape[1] + 1)
        hidden = (input_ids * positions).unsqueeze(-1) + torch.arange(FEATURE_WIDTH)
        return SimpleNamespace(hidden_states=(torch.zeros_like(hidden), hidden))

    def encode(self, model, tokenizer):
        return _encode_batch(self.records, self.batch, model, tokenizer, torch, np, 'cpu')

    def test_original_n_padding_pooling_and_both_strands(self):
        values = self.encode(self.model, self.tokenize)
        self.assertEqual(self.sequences, [['CGTN', 'ANNN'], ['ACGN', 'NTNN']])
        self.assertEqual(values.dtype, np.float32)
        # CGT and ACG yield 20/3 and 14/3. AN and NT yield 19/2 and 17/2.
        expected = np.array([[17 / 3], [9]], dtype=np.float32) + np.arange(FEATURE_WIDTH, dtype=np.float32)
        np.testing.assert_allclose(values, expected, rtol=0, atol=0.000125)

    def test_wrong_token_count_is_rejected(self):
        def short_tokens(*args, **kwargs):
            return {'input_ids': self.tokenize(*args, **kwargs)['input_ids'][:, :-1]}
        with self.assertRaisesRegex(ValueError, 'one token per base'):
            self.encode(self.model, short_tokens)

    def test_wrong_hidden_shape_and_nonfinite_values_are_rejected(self):
        def bad_shape(**kwargs):
            hidden = self.model(**kwargs).hidden_states[-1]
            return SimpleNamespace(hidden_states=(hidden[:, :, :-1],))

        def nonfinite(**kwargs):
            hidden = self.model(**kwargs).hidden_states[-1].float()
            hidden[0, 0, 0] = float('nan')
            return SimpleNamespace(hidden_states=(hidden,))

        for model, error in ((bad_shape, 'hidden-state shape'), (nonfinite, 'NaN/Inf')):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.encode(model, self.tokenize)

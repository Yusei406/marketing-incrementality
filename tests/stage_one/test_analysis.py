import unittest
import numpy as np
from scipy.stats import norm
from incrementality.stage_one.analysis import holm, interaction


class StageOneTests(unittest.TestCase):
    def test_holm_known_example_and_permutation(self):
        p=np.array([.01,.03,.04,.5])
        np.testing.assert_allclose(holm(p),[.04,.09,.09,.5])
        perm=np.array([2,0,3,1])
        np.testing.assert_allclose(holm(p[perm])[np.argsort(perm)],holm(p))

    def test_holm_requires_whole_family_and_valid_pvalues(self):
        self.assertGreater(holm([.007,.008,.5,.9])[0],holm([.007])[0])
        np.testing.assert_allclose(holm([0,1,1]),[0,1,1])
        for invalid in [[],[np.nan],[-.1],[1.1]]:
            with self.assertRaises(ValueError):holm(invalid)

    def test_interaction_is_difference_of_effects(self):
        low={'estimate':.02-.01,'standard_error':.002}
        high={'estimate':.05-.03,'standard_error':.003}
        gap=interaction(low,high)
        self.assertAlmostEqual(gap['estimate'],.01)
        self.assertNotAlmostEqual(gap['estimate'],.05-.02)
        self.assertAlmostEqual(gap['standard_error'],np.sqrt(.002**2+.003**2))
        self.assertAlmostEqual(gap['p_raw'],2*norm.sf(.01/np.sqrt(.002**2+.003**2)))

    def test_simultaneous_interval_is_wider_than_marginal(self):
        self.assertGreater(norm.ppf(1-.05/(2*4)),norm.ppf(.975))
        np.testing.assert_allclose(norm.ppf(1-.05/2),norm.ppf(.975))


if __name__=='__main__':unittest.main()

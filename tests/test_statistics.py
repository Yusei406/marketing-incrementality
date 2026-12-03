import unittest

import numpy as np

from incrementality.statistics import (difference_in_means, ipw_scores,
    paired_stratified_bootstrap, top_fraction)


class StatisticalTests(unittest.TestCase):
    def test_known_effect_synthetic_experiment(self):
        rng = np.random.default_rng(17)
        n = 120000
        x = rng.integers(0,2,n)
        t = rng.binomial(1,.5,n)
        # Random assignment; known additive treatment effect 0.4 for x=1.
        y = .2+x*.1+t*(.4*x)+rng.normal(0,.1,n)
        score = ipw_scores(y,t,.5)
        self.assertAlmostEqual(score.mean(), .2, delta=.012)
        self.assertAlmostEqual(np.mean(x*score), .2, delta=.012)
        self.assertAlmostEqual(np.mean((1-x)*score), 0, delta=.012)
        self.assertAlmostEqual(difference_in_means(y,t)['estimate'], .2, delta=.012)

    def test_none_all_probability_and_candidate_denominator(self):
        t = np.array([1,1,0,0])
        y = np.array([1,0,0,0])
        score = ipw_scores(y,t,.5)
        self.assertEqual(np.mean(np.zeros(4)*score),0)
        self.assertEqual(np.mean(np.ones(4)*score),.5)
        self.assertEqual(np.mean(np.array([1,0,0,0])*score)*1000,500)
        self.assertNotEqual(ipw_scores(y,t,1/3).mean(), score.mean())

    def test_finite_sample_ipw_need_not_equal_mean_difference(self):
        t = np.array([1,1,1,0,0])
        y = np.array([1,1,0,1,1])
        self.assertAlmostEqual(ipw_scores(y,t).mean(), 0)
        self.assertAlmostEqual(difference_in_means(y,t)['estimate'], -1/3)

    def test_paired_bootstrap_preserves_dependence(self):
        z = np.array([0.,1.,2.,0.,3.,4.])
        t = np.array([0,0,0,1,1,1])
        draws = paired_stratified_bootstrap(np.column_stack([z,z,2*z]),t,2000,41)
        np.testing.assert_array_equal(draws[:,0]-draws[:,1],0)
        np.testing.assert_allclose(draws[:,2],2*draws[:,0],atol=1e-14)
        self.assertAlmostEqual(draws[:,0].mean(),z.mean(),delta=.05)

    def test_compressed_bootstrap_variance_equals_empirical_resampling(self):
        z = np.array([0,0,0,2,0,0,4,4.],float)
        t = np.array([0]*4+[1]*4)
        draws = paired_stratified_bootstrap(z,t,20000,5)[:,0]
        expected = sum(4*z[t==a].var(ddof=0)/len(z)**2 for a in [0,1])
        self.assertAlmostEqual(draws.var(),expected,delta=.02)

    def test_top_fraction_deterministic_ties_and_capacity(self):
        ids=np.array(['d','a','c','b'])
        actual=top_fraction([1,1,1,1],ids,.5)
        np.testing.assert_array_equal(actual,[0,1,0,1])
        perm=np.array([3,2,1,0])
        permuted=top_fraction(np.ones(4)[perm],ids[perm],.5)
        np.testing.assert_array_equal(permuted[np.argsort(perm)],actual)
        self.assertEqual(top_fraction(np.ones(7),np.arange(7),.3).sum(),2)
        self.assertEqual(top_fraction(np.ones(7),np.arange(7),0).sum(),0)
        self.assertEqual(top_fraction(np.ones(7),np.arange(7),1).sum(),7)

    def test_invalid_inputs_fail(self):
        with self.assertRaises(ValueError): ipw_scores([1],[2])
        with self.assertRaises(ValueError): ipw_scores([1],[1],0)
        with self.assertRaises(ValueError): top_fraction([np.nan],['a'],.3)


if __name__ == '__main__': unittest.main()

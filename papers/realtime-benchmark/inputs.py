"""Write the paper's generated inputs to build/: the numbers that the text quotes, the figures, the example prompt, and
environment.txt, the record of the environment that builds the PDF.

The text quotes every number as \\R{key}, so none is typed by hand, and a key missing here stops the build. The checks
below guard the claims that the text makes in words.

The Results section reports the preregistered statistics, which the run saved (primary.json, secondary.json). The
Discussion is exploratory: this script computes it from the run's saved losses, differences, forecasts and actual
shares, all tracked by git. The paper calls the plan's horizon h the publication lag, written ell.
"""
import sys

STARTUP = set(sys.modules)      # loaded before this script ran, such as by the venv's .pth files

import calendar                                                                 # noqa: E402
import json                                                                     # noqa: E402
import platform                                                                 # noqa: E402
import subprocess                                                               # noqa: E402
from importlib.metadata import packages_distributions, version                  # noqa: E402
from pathlib import Path                                                        # noqa: E402

import matplotlib                                                               # noqa: E402

matplotlib.use('pgf')
import matplotlib.pyplot as plt                                                 # noqa: E402
import numpy as np                                                              # noqa: E402
import pandas as pd                                                             # noqa: E402
from matplotlib.ticker import FuncFormatter, MultipleLocator                    # noqa: E402
from scipy import stats as st                                                   # noqa: E402

from salt.data import state                                                      # noqa: E402
from salt.realtime import RUNS, stats                                            # noqa: E402
from salt.realtime import months as M                                            # noqa: E402
from salt.twin import prompts                                                    # noqa: E402

RUN = RUNS / '2026-11-22-benchmark'
BUILD = Path(__file__).parent / 'build'

STYLE = Path(__file__).parents[1] / 'salt.mplstyle'                              # shared by every paper

PERSISTENCE = 'smooth/-/a1.0'   # exponential smoothing with alpha = 1: the latest available shares
TRANSITION = [202412, 202501]   # the data ends of the simple picks that failed at the change of president
POWER = 0.8                     # the power at which the minimum detectable difference is stated


def tracked(path):
    """path, after checking that git tracks it. The paper reads only tracked files, so it builds from a clone."""
    check = subprocess.run(['git', 'ls-files', '--error-unmatch', path.name], cwd=path.parent, capture_output=True)
    if check.returncode:
        sys.exit(f'{path} is not tracked by git. The paper reads only tracked files: add it to git if it may be '
                 'published, or else read aggregate results that a run saves from it.')
    return path


def num(x, digits):
    """x rounded to `digits` places, with a typeset minus sign."""
    return f'{x:.{digits}f}'.replace('-', r'\textminus{}')


def pct(x):
    return num(100 * x, 0) + r'\%'


def about(n, unit):
    """A count rounded to the nearest multiple of `unit`, halves up (Python's round sends 265 to 260), with commas."""
    return f'{unit * int(n // unit + (n % unit * 2 >= unit)):,}'


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def month(yyyymm):
    return f'{calendar.month_name[yyyymm % 100]} {yyyymm // 100}'


def short(yyyymm):
    return f'{calendar.month_abbr[yyyymm % 100]} {yyyymm // 100}'


def span(first, last):
    """A short month range, such as 'Aug 2024--Sep 2026' or 'Mar--Sep 2026'."""
    start = calendar.month_abbr[first % 100] + ('' if first // 100 == last // 100 else f' {first // 100}')
    return f'{start}--{calendar.month_abbr[last % 100]} {last // 100}'


def primary_values(name, r):
    """The plan also reports the interval as a share of the simple pick's avoidable loss. The paper reports the
    relative difference 1 - mean twin loss / mean simple loss instead, as a point estimate only (Limitations)."""
    return {f'{name}.T': str(r['T']), f'{name}.first': month(r['first_month']), f'{name}.last': month(r['last_month']),
            f'{name}.span': span(r['first_month'], r['last_month']),
            f'{name}.mean': num(r['mean'], 4), f'{name}.lo': num(r['lo'], 4), f'{name}.hi': num(r['hi'], 4),
            f'{name}.stat': num(r['statistic'], 2), f'{name}.df': str(r['df']), f'{name}.p': num(r['p'], 2),
            f'{name}.simple': num(r['simple_mean_loss'], 4), f'{name}.twin': num(r['twin_mean_loss'], 4),
            f'{name}.rel': pct(1 - r['twin_mean_loss'] / r['simple_mean_loss'])}


def secondary_values(s):
    show = lambda v, digits: v if isinstance(v, str) else num(v, digits)
    values = {'curve.T': str(len(s['months'])), 'curve.first': month(s['months'][0]),
              'curve.last': month(s['months'][-1]), 'curve.span': span(s['months'][0], s['months'][-1])}
    for name, digits in [('rho', 2), ('slope', 5), ('breakeven', 1)]:
        values |= {name: show(s[name]['estimate'], digits), f'{name}.lo': show(s[name]['lo'], digits),
                   f'{name}.hi': show(s[name]['hi'], digits)}
    return values


def test_values(name, r):
    """A Diebold-Mariano test of an exploratory comparison: mean, interval and p."""
    return {f'{name}.mean': num(r['mean'], 4), f'{name}.lo': num(r['lo'], 4), f'{name}.hi': num(r['hi'], 4),
            f'{name}.p': num(r['p'], 2), f'{name}.T': str(r['T'])}


def numbers_tex(values):
    lines = [f'% Written by inputs.py from {RUN.relative_to(RUNS.parent.parent)}. Do not edit.',
             r'\makeatletter',
             r'\newcommand\R[1]{\ifcsname salt@R@#1\endcsname\csname salt@R@#1\endcsname'
             r'\else\PackageError{numbers}{No result named #1}{Add it to inputs.py.}\fi}']
    lines += [rf'\@namedef{{salt@R@{key}}}{{{value}}}' for key, value in values.items()]
    return '\n'.join(lines + [r'\makeatother', ''])


# Exploratory analyses (the Discussion)

def horizon_losses(losses):
    """losses with the horizon of each forecast: the months from its data end to its target month."""
    return losses.assign(h=[M.index(m) - M.index(e) for m, e in zip(losses.month, losses.data_end)])


def power(d, se, df):
    """The power of the two-sided 5% test with t(df) critical values when the true mean difference is d."""
    c = st.t.ppf(1 - stats.LEVEL / 2, df)
    nc = d / se
    return st.nct.sf(c, df, nc) + st.nct.cdf(-c, df, nc)


def detectable(se, df, target=POWER):
    """The smallest true difference that the test detects with probability `target`, by bisection."""
    lo, hi = 0.0, 10 * se
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if power(mid, se, df) < target else (lo, mid)
    return hi


def months_needed(d, se, T, target=POWER):
    """The number of target months at which a true difference d is detected with probability `target`, if the
    long-run variance stays as estimated: the standard error shrinks with the square root of the months, and the
    degrees of freedom grow as 2 m(T)."""
    for n in range(T, 2000):
        if power(d, se * np.sqrt(T / n), 2 * stats.bandwidth(n)) >= target:
            return n
    raise ValueError('more than 2,000 months')


def balance(f):
    """The net balance, the favourable share minus the unfavourable share, averaged over the five items."""
    return (f['fav'] - f['unf']).mean()


def exploratory(losses, differences, candidates, actual, forecasts, primary):
    values, out = {}, {}
    L = horizon_losses(losses)
    targets = M.between(*M.PRIMARY)

    # Each pick and every fixed candidate at the operating point, against persistence
    at2 = L[(L.h == M.OPERATING_HORIZON) & L.month.isin(targets)].pivot(index='month', columns='candidate',
                                                                          values='loss')
    assert at2.notna().all().all() and at2.shape == (len(targets), len(candidates))
    d2 = differences[differences.horizon == M.OPERATING_HORIZON].set_index('month').loc[targets]
    pers = at2[PERSISTENCE]
    test = stats.diebold_mariano(d2.d.to_numpy())
    assert np.isclose(test['mean'], primary['mean']) and np.isclose(test['se'], primary['se'])
    for name, pick in [('twin', d2.twin_loss), ('simple', d2.simple_loss)]:
        values |= test_values(f'pers.{name}', stats.diebold_mariano((pers - pick).to_numpy()))
    values['pers.loss'] = num(pers.mean(), 4)
    assert pers.mean() < min(d2.twin_loss.mean(), d2.simple_loss.mean())       # "persistence had the lowest mean loss"

    mean = at2.mean().sort_values()
    cls = candidates.set_index('candidate').cls
    rank = int((mean < mean[PERSISTENCE]).sum()) + 1
    below = mean[mean < mean[PERSISTENCE]].index
    best = {c: mean[cls[mean.index] == c].index[0] for c in ['twin', 'simple']}
    assert best['simple'].startswith('two-stage/D+P/smooth') and best['twin'] == 'shift/D+P/k1'
    assert all(c.startswith('two-stage/D+P') or c.startswith('two-stage/D+M+P') for c in mean.index[:9])
    assert all(cls[c] == 'simple' for c in mean.index[:9])                    # "the nine best are two-stage models"
    values |= {'pers.rank': ordinal(rank), 'cands': str(len(mean)),
               'pers.below.twin': str((cls[below] == 'twin').sum()),
               'pers.below.simple': str((cls[below] == 'simple').sum()),
               'best.simple': num(mean[best['simple']], 4), 'best.twin': num(mean[best['twin']], 4)}
    out['mean'], out['cls'] = mean, cls

    # Which candidates the classes picked at the 26 data ends of the primary test
    family = d2.simple.str.split('/').str[0]
    twin_model, twin_k = d2.twin.str.split('/').str[0], d2.twin.str.split('/').str[2]
    assert set(family) == {'two-stage', 'ridge', 'gb'}       # "the simple class never picked a time-series model"
    values |= {'picks.twostage': str((family == 'two-stage').sum()), 'picks.ridge': str((family == 'ridge').sum()),
               'picks.gb': str((family == 'gb').sum()),
               'picks.dp': str((d2.simple.str.split('/').str[1] == 'D+P').sum()),
               'picks.shift': str((twin_model == 'shift').sum()), 'picks.k1': str((twin_k == 'k1').sum()),
               'picks.k6': str((twin_k == 'k6').sum())}

    # What knowing who answers was worth. The shifted twin on D with k = 1 reproduces the data end's shares and moves
    # them only through the change in who answers, because its prompts hold no state variables.
    cond = stats.diebold_mariano((pers - at2['shift/D/k1']).to_numpy())
    values |= test_values('cond', cond)

    # The change of president: the two target months whose simple picks were made at the TRANSITION data ends
    hit = d2[d2.data_end.isin(TRANSITION)]
    assert list(hit.index) == [202502, 202503]
    assert list(hit.simple) == ['ridge/D+P/h12', 'gb/D+P/h12']
    assert set(d2.d.nlargest(2).index) == set(hit.index)                      # "the two largest differences"
    rest = stats.diebold_mariano(d2.d.drop(hit.index).to_numpy())
    values |= test_values('rest', rest)
    values |= {'d.feb': num(hit.d.loc[202502], 3), 'd.mar': num(hit.d.loc[202503], 3),
               'd.share': pct(hit.d.sum() / d2.d.sum()), 'positive': str((d2.d > 0).sum())}
    for name, m in [('feb', 202502), ('mar', 202503)]:
        values |= {f'simple.{name}': num(hit.simple_loss.loc[m], 3), f'twin.{name}': num(hit.twin_loss.loc[m], 3),
                   f'pers.{name}': num(pers.loc[m], 3)}

    # Why the rule picked the ridge logit on D+P at data end December 2024: its validation losses at lag 2
    simple_names = list(candidates.loc[candidates.cls == 'simple', 'candidate'])
    val = L[(L.h == M.OPERATING_HORIZON) & L.candidate.isin(simple_names)].pivot(index='candidate', columns='month',
                                                                                   values='loss')
    vm = M.validation_months(202412)
    assert vm == M.between(202407, 202412)
    pick, prev = 'ridge/D+P/h12', d2.loc[d2.data_end == 202411, 'simple'].item()      # prev: the pick a month before
    assert d2.loc[d2.data_end == 202412, 'simple'].item() == pick and prev == 'two-stage/D+P/smooth-a0.8'
    early = val[vm[:-1]].mean(axis=1).rank(method='min')
    score = val[vm].mean(axis=1)
    assert score.idxmin() == pick
    assert val[202412].median() > 3 * val[vm[:-1]].stack().median()       # "several times larger than in earlier months"
    values |= {'sel.rank': ordinal(int(early[pick])), 'sel.dec.pick': num(val.loc[pick, 202412], 4),
               'sel.dec.prev': num(val.loc[prev, 202412], 4), 'sel.score.pick': num(score[pick], 4),
               'sel.score.prev': num(score[prev], 4), 'sel.score.dmp': num(score['ridge/D+M+P/h12'], 4)}
    # The same model on D+M+P: its rank in that selection, and its February loss had it been picked
    dmp = 'ridge/D+M+P/h12'
    assert val.loc[dmp, 202502] < val.loc[pick, 202502] / 1.9      # "half that of the D+P pick"
    values |= {'sel.rank.dmp': ordinal(int(score.rank(method='min')[dmp])), 'dmp.feb': num(val.loc[dmp, 202502], 3)}
    A0 = actual.set_index(['month', 'item'])
    F0 = forecasts.set_index(['candidate', 'data_end', 'month', 'item'])
    item_loss = lambda c: ((F0.loc[(c, 202410, 202412)][['fav', 'unf']] - A0.loc[202412][['fav', 'unf']]) ** 2).sum(axis=1)
    lp, ln = item_loss(pick), item_loss(PERSISTENCE)
    assert (lp.drop('DUR') > ln.drop('DUR')).all() and lp['DUR'] < ln['DUR']   # "its edge came entirely from DUR"
    values |= {'sel.dur.pick': num(lp['DUR'], 4), 'sel.dur.naive': num(ln['DUR'], 3)}
    dur = lambda c: (F0.loc[(c, 202410, 202412, 'DUR'), 'fav'] - F0.loc[(c, 202410, 202412, 'DUR'), 'unf'])
    actual_dur = lambda m: A0.loc[(m, 'DUR'), 'fav'] - A0.loc[(m, 'DUR'), 'unf']
    assert dur(pick) > dur('ridge/D/h12') and actual_dur(202412) > actual_dur(202411)  # "raised its DUR ... rose too"
    assert d2.loc[d2.data_end == 202501, 'simple'].item() == 'gb/D+P/h12'
    assert d2.loc[d2.data_end == 202502, 'simple'].item().startswith('two-stage')    # "returned to two-step models"

    # The forecasts of February 2025 made at December 2024, by net balance
    A = actual.set_index(['month', 'item'])
    F = forecasts.set_index(['candidate', 'data_end', 'month', 'item'])
    feb = hit.loc[202502]
    simple_bal = balance(F.loc[(feb.simple, 202412, 202502)])
    twin_bal = balance(F.loc[(feb.twin, 202412, 202502)])
    dec_bal, feb_bal = balance(A.loc[202412]), balance(A.loc[202502])
    assert simple_bal > 0 > dec_bal > feb_bal and abs(twin_bal - dec_bal) < 0.01   # "the twin stayed at December's"
    values |= {'bal.simple': num(simple_bal, 2), 'bal.twin': num(twin_bal, 2), 'bal.dec': num(dec_bal, 2),
               'bal.feb': num(feb_bal, 2)}
    # The same fit's forecasts of January (Democratic president) and February (Republican president), on each set
    jump = {s: balance(F.loc[(f'ridge/{s}/h12', 202412, 202502)]) - balance(F.loc[(f'ridge/{s}/h12', 202412, 202501)])
            for s in ['D', 'D+P', 'D+M+P']}
    assert jump['D+P'] > 4 * max(abs(jump['D']), abs(jump['D+M+P']))          # "most of the rise"
    values |= {'bal.dp.jan': num(balance(F.loc[(feb.simple, 202412, 202501)]), 2), 'jump.dp': num(jump['D+P'], 2),
               'jump.d': num(jump['D'], 2), 'jump.dmp': num(jump['D+M+P'], 2)}

    # "Their simple picks forecast a positive net balance for every month from February 2025 on, whereas the actual
    # balance stayed negative"
    for e in TRANSITION:
        pick = d2.loc[d2.data_end == e, 'simple'].item()
        later = F.loc[pick].loc[e].reset_index().query('month >= 202502')
        bal = (later.fav - later.unf).groupby(later.month).mean()
        assert (bal > 0).all() and (A.loc[list(bal.index)].eval('fav - unf').groupby(level=0).mean() < 0).all()

    # The curve without the forecasts made at the TRANSITION data ends
    window = M.between(*M.CURVE)
    dc = differences[differences.month.isin(window)]
    D = dc.pivot(index='month', columns='horizon', values='d').loc[window, M.HORIZONS]
    without = dc[~dc.data_end.isin(TRANSITION)].groupby('horizon').d.mean().loc[M.HORIZONS]
    assert (without < 0).all()                                                 # "negative at every horizon"
    n_transition = dc[dc.data_end.isin(TRANSITION)].groupby('horizon').size().reindex(M.HORIZONS, fill_value=0)
    assert list(n_transition) == [0] * 4 + [1] + [2] * 7                       # "one at lag 5 and two from lag 6"
    values |= {'without.min': num(without.min(), 4), 'without.max': num(without.max(), 4)}
    out['D'], out['without'] = D, without

    # The first four months under the new president, and the months outside them
    first = M.between(202502, 202505)
    outside = [m for m in targets if m not in first]
    out_means = {'pers': pers.loc[outside].mean(), 'twin': d2.twin_loss.loc[outside].mean(),
                 'simple': d2.simple_loss.loc[outside].mean()}
    assert out_means['pers'] > max(out_means['twin'], out_means['simple'])  # "both picks were slightly better"
    values |= {f'outside.{k}': num(v, 4) for k, v in out_means.items()}
    values |= {f'first.{k}': num(v.loc[first].mean(), 4)
               for k, v in [('pers', pers), ('twin', d2.twin_loss), ('simple', d2.simple_loss)]}
    values['outside.T'] = str(len(outside))

    # Power of the primary test: the smallest difference detected with 80% probability, and the target months a
    # difference of a given size would need if the long-run variance stayed as estimated
    se, df, T, simple_loss = primary['se'], primary['df'], primary['T'], primary['simple_mean_loss']
    mde = detectable(se, df)
    values |= {'mde': num(mde, 4), 'mde.rel': pct(mde / simple_loss)}
    for name, share in [('quarter', 0.25), ('half', 0.5)]:
        values[f'needed.{name}'] = about(months_needed(share * simple_loss, se, T), 10)

    # The forecasts the two analyses use, and those an earlier study (notebooks 03 to 06) or the checks of the plan's
    # section 2 had made. A forecast is one candidate, data end and target month. The earlier study fitted once at
    # July 2024 and forecast August 2024 to February 2026; its ridge logit, boosting and calibrated twins are the
    # candidates below, verified against its saved predictions. The checks recalibrated twins on the previous month and
    # used the latest month's shares, at lag 1; the plan does not say which twins, so every twin with k = 1 counts.
    key = lambda c, e, m: list(zip(c, e, m))
    picks = pd.concat([differences.rename(columns={'simple': 'c'}), differences.rename(columns={'twin': 'c'})])
    lag2 = L[L.h == M.OPERATING_HORIZON]
    def needed(last_validation, chosen):
        sel = lag2[lag2.month.between(M.FIRST_VALIDATION, last_validation)]
        return set(key(sel.candidate, sel.data_end, sel.month)) | set(key(chosen.c, chosen.data_end, chosen.month))
    primary_set = needed(202607, picks[(picks.horizon == 2) & picks.month.isin(targets)])
    secondary_set = needed(202608, picks[picks.month.isin(M.between(*M.CURVE))])
    c, early = L.candidate, L.month.between(202408, 202602)
    earlier = ((c.str.match(r'^(ridge|gb)/[^/]+/hnone$') | c.str.match(r'^(shift|scale)/[^/]+/(k6|kall)$'))
               & (L.data_end == 202407) & early)
    checks = (c.str.match(r'^(shift|scale)/[^/]+/k1$') | (c == PERSISTENCE)) & (L.h == 1) & early
    seen = set(key(L.candidate[earlier | checks], L.data_end[earlier | checks], L.month[earlier | checks]))
    for name, s in [('primary', primary_set), ('secondary', secondary_set)]:
        values |= {f'seen.{name}': str(len(s & seen)), f'need.{name}': f'{len(s):,}'}
    assert (len(primary_set), len(primary_set & seen), len(secondary_set), len(secondary_set & seen)) == (2396, 24, 2838, 29)
    assert primary_set <= secondary_set
    values['seen.share'] = pct(len(secondary_set & seen) / len(secondary_set))

    # Context: web respondents per month in the evaluation window, to the hundred. actual.csv holds each item's
    # answerers, and the most-answered item can miss a few respondents, so only the rounded count is exact enough.
    per_month = actual[actual.month.isin(targets)].groupby('month').interviews.max()
    values |= {'resp.min': about(per_month.min(), 100), 'resp.max': about(per_month.max(), 100)}

    # Context: the length in days of the interview windows of February 2017 to the last month, ends included
    w = pd.read_csv(tracked(state.WINDOWS), parse_dates=['interview_start', 'interview_end'])
    w = w[w.YYYYMM.between(201702, M.LAST_MONTH)]
    days = (w.interview_end - w.interview_start).dt.days + 1
    values |= {'window.min': str(days.min()), 'window.max': str(days.max())}
    out['monthly'] = pd.DataFrame({'twin': d2.twin_loss, 'simple': d2.simple_loss, 'persistence': pers})
    return values, out


# Figures

def month_axis(ax, months):
    x = np.arange(len(months))
    ticks = [i for i, m in enumerate(months) if m % 100 in (2, 8)]
    ax.set_xticks(ticks, [short(months[i]) for i in ticks])
    ax.set_xticks(x, minor=True)
    ax.tick_params(axis='x', which='minor', length=1.86, width=0.5)
    return x


def monthly_figure(monthly, path):
    months = list(monthly.index)
    with plt.style.context(STYLE):
        fig, ax = plt.subplots()
        x = month_axis(ax, months)
        for m, label, side in [(202412, 'Election', 'right'), (202502, 'New president', 'left')]:
            i = months.index(m) - 0.5
            ax.axvline(i, color='0.65', lw=0.5)
            ax.text(i + (0.3 if side == 'left' else -0.3), 0.0585, label, va='top', ha=side, fontsize=10)
        ax.plot(x, monthly.persistence, color='C2', lw=0.81, ls=(0, (3, 2)), label='Naïve forecast')
        ax.plot(x, monthly.simple, color='C1', label='Simple model pick')
        ax.plot(x, monthly.twin, color='C0', label='Twin pick')
        ax.set_xlim(-0.6, len(months) - 0.4)
        ax.set_ylim(0, 0.06)
        ax.yaxis.set_major_locator(MultipleLocator(0.01))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f'${y:.2f}$'))
        ax.set_ylabel(r'Loss $L$')
        ax.legend(loc='upper right', bbox_to_anchor=(1, 0.8), handlelength=2)
        fig.savefig(path)
        plt.close(fig)


def curve_figure(D, without, path):
    h = np.array(M.HORIZONS)
    curve = D.to_numpy().mean(axis=0)
    draws = np.array([D.to_numpy()[i].mean(axis=0) for i in stats.block_draws(len(D))])
    lo, hi = np.quantile(draws, [stats.LEVEL / 2, 1 - stats.LEVEL / 2], axis=0, method='inverted_cdf')
    with plt.style.context(STYLE):
        fig, ax = plt.subplots()
        ax.axhline(0, color='0.65', lw=0.5)
        ax.fill_between(h, lo, hi, color='0.88', lw=0, label='Pointwise 95% band')
        ax.plot(h, curve, color='C2', marker='o')
        ax.plot(h, without.to_numpy(), color='C2', lw=0.81, ls=(0, (3, 2)),
                label='Without forecasts from answers\nup to December 2024 or January 2025')
        ax.set_xticks(h)
        ax.yaxis.set_major_locator(MultipleLocator(0.005))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f'${y:.3f}$'))
        ax.set_xlabel(r'Publication lag $\ell$ (months)')
        ax.set_ylabel(r'Mean difference in loss $\bar d(\ell)$')
        ax.legend(loc='upper left', handlelength=2)
        fig.savefig(path)
        plt.close(fig)
    return lo, hi


FAMILIES = [('shift', 'Shifted twin'), ('scale', 'Scaled twin'), ('smooth', 'Simple exp. smoothing'),
            ('ridge', 'Ridge logistic reg.'), ('gb', 'Gradient-boosted trees'), ('two-stage', 'Two-step models')]


def candidates_figure(mean, cls, candidates, picks, path):
    model = candidates.set_index('candidate').model
    with plt.style.context(STYLE):
        fig, ax = plt.subplots()
        for y, (key, label) in enumerate(FAMILIES):
            names = [c for c in mean.index if model[c] == key]
            color = 'C0' if cls[names[0]] == 'twin' else 'C1'
            ax.scatter(mean[names], np.full(len(names), y), s=14, color=color, alpha=0.7, lw=0)
        for x, color, ls, label in [(mean[PERSISTENCE], 'C2', (0, (3, 2)), 'Naïve forecast'),
                                    (picks['twin'], 'C0', (0, (1, 1.5)), 'Twin pick'),
                                    (picks['simple'], 'C1', (0, (1, 1.5)), 'Simple model pick')]:
            ax.axvline(x, color=color, lw=0.81, ls=ls, label=label)
        ax.set_yticks(range(len(FAMILIES)), [label for _, label in FAMILIES])
        ax.set_ylim(-0.6, len(FAMILIES) - 0.4)
        ax.legend(loc='upper right', handlelength=2)
        ax.invert_yaxis()
        ax.set_xscale('log')
        ticks = [0.005, 0.01, 0.02, 0.05]
        ax.set_xticks(ticks, [f'${t}$' for t in ticks])
        ax.xaxis.set_minor_formatter(FuncFormatter(lambda *_: ''))
        ax.set_xlabel('Mean loss')
        fig.savefig(path)
        plt.close(fig)


# The example prompt (appendix A)

EXAMPLE = {'AGE': 45, 'SEX': 'female', 'REGION': 'S', 'MARRY': 'married', 'NUMKID': 2, 'NUMADT': 2, 'EDUC': 4,
           'YTL5': 3, 'HOMEOWN': 'own', 'INVEST': 1, 'POLAFF': 'Ind'}     # a made-up respondent, not from the data
EXAMPLE_MONTH, EXAMPLE_ITEM = 202502, 'PEXP'


def latex_text(s):
    table = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$', '&': r'\&', '#': r'\#', '_': r'\_',
             '%': r'\%', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '-': '-{}'}
    return ''.join(table.get(ch, ch) for ch in s)


def prompt_tex():
    """The system and user messages of the twin on D+M+P for the made-up respondent, in February 2025, as LaTeX."""
    for path in sorted(state.ALFRED.glob('*.csv')) + [state.WINDOWS]:
        tracked(path)
    S = state.build([EXAMPLE_MONTH]).set_index('YYYYMM').loc[EXAMPLE_MONTH]
    system = prompts.system_message(pd.Series(EXAMPLE), S, 'demographics_macro_politics')
    user = prompts.user_message(EXAMPLE_ITEM)

    def block(text):
        paragraphs = text.split('\n\n')
        return '\\par\\vskip 3.00pt\n'.join('\\\\\n'.join(latex_text(line) for line in p.split('\n')) for p in paragraphs)
    # The prompt's levels: a message's label is 4.86pt from its text, its paragraphs 3.00pt apart, the messages 6.18pt
    label = r'{\normalfont\bfseries %s message}\par\vskip 4.86pt'
    return '\n'.join([label % 'System', block(system), r'\par\vskip 6.18pt', label % 'User', block(user), ''])


def environment():
    """The Python version, the version of every package this script has loaded, and the TeX Live snapshot."""
    names = packages_distributions()
    loaded = {dist for module in set(sys.modules) - STARTUP for dist in names.get(module.split('.')[0], [])}
    loaded -= {'situation-aware-llm-twins'}                                       # this repository's own package
    folder = Path(__file__).parent
    lines = [f'# Written by papers/{folder.name}/inputs.py: the environment that built {folder.name}.pdf. The packages',
             f'# are those that inputs.py loads; `uv pip install -r papers/{folder.name}/environment.txt` installs them.',
             f'# Python {platform.python_version()}']
    tex = subprocess.run(['pdflatex', '--version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    root = subprocess.run(['kpsewhich', '-var-value', 'SELFAUTOPARENT'], capture_output=True, text=True).stdout.strip()
    tlpdb = Path(root) / 'tlpkg' / 'texlive.tlpdb'
    if tlpdb.exists():
        revision = max(int(line.split()[1]) for line in tlpdb.read_text().splitlines() if line.startswith('revision '))
        tex += f', packages at TeX Live revision r{revision}'
    lines.append(f'# {tex}')
    lines += sorted(f'{dist}=={version(dist)}' for dist in loaded)
    return '\n'.join(lines + [''])


def main():
    primary = json.loads(tracked(RUN / 'primary.json').read_text())
    secondary = json.loads(tracked(RUN / 'secondary.json').read_text())
    meta = json.loads(tracked(RUN / 'run.json').read_text())
    losses = pd.read_csv(tracked(RUN / 'losses.csv'))
    differences = pd.read_csv(tracked(RUN / 'differences.csv'))
    candidates = pd.read_csv(tracked(RUN / 'candidates.csv'))
    actual = pd.read_csv(tracked(RUN / 'actual.csv'))
    forecasts = pd.read_parquet(tracked(RUN / 'forecasts.parquet'))

    # Claims the text makes in words
    assert meta['units_with_errors'] == {}
    assert primary['outcome'] == 'neither shown more accurate'
    # A positive d means that the twin pick's loss is the lower
    assert abs(primary['mean'] - (primary['simple_mean_loss'] - primary['twin_mean_loss'])) < 1e-12
    assert sorted(int(h) for h in secondary['curve']) == list(range(1, 13))
    assert [secondary['curve'][str(h)] < 0 for h in range(1, 13)] == [True] * 5 + [False] * 7
    repro = meta['reproduction']
    assert repro['max_abs_difference'] == 0.0 and repro['share_identical'] == 1.0

    values = {'run': rf'\path{{experiments/realtime/{meta["name"]}}}',
              'twins': rf'\path{{experiments/realtime/{meta["twins"]["name"]}}}',
              'repro.prompts': f"{repro['prompts_compared']:,}", 'units': f"{meta.get('units', 0):,}"}
    values |= primary_values('primary', primary)
    for name in ['known', 'unseen']:
        values |= primary_values(name, primary['subperiods'][name])
    values |= secondary_values(secondary)
    counts = candidates.groupby('model').size()
    values |= {f'n.{model}': str(n) for model, n in counts.items()}
    values |= {'n.twin': str((candidates.cls == 'twin').sum()), 'n.simple': str((candidates.cls == 'simple').sum())}

    more, out = exploratory(losses, differences, candidates, actual, forecasts, primary)
    values |= more
    assert np.allclose(out['D'].mean(axis=0).to_numpy(), [secondary['curve'][str(h)] for h in M.HORIZONS])

    BUILD.mkdir(exist_ok=True)
    (BUILD / 'numbers.tex').write_text(numbers_tex(values))
    monthly_figure(out['monthly'], BUILD / 'monthly.pgf')
    curve_figure(out['D'], out['without'], BUILD / 'curve.pgf')
    picks = {'twin': primary['twin_mean_loss'], 'simple': primary['simple_mean_loss']}
    candidates_figure(out['mean'], out['cls'], candidates, picks, BUILD / 'candidates.pgf')
    (BUILD / 'prompt.tex').write_text(prompt_tex())
    (BUILD / 'environment.txt').write_text(environment())


if __name__ == '__main__':
    main()

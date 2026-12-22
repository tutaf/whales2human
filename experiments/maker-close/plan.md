# Plan: does the unbroken rhythm name the right whale on close pairs?

Owner @tutaf. Agent: Claude Opus 5.6. Committed before any made-up case was scored.

[#1338](https://github.com/DenisSergeevitch/whales2human/pull/1338) by @Danikanik names the maker of clicks listed on two tags: the
list that keeps its pace where the other breaks off. It was right in 45 of 45 stretches on one distant pair. On close pairs, where most
double listing occurs, order of arrival cannot check it. Here we make double listings whose maker we know.

**Rule under test.** `bouts()` and `maker()` of `click_maker.py` at commit 4416e42, unchanged.

**Data.** S429C click times on the seven close pairs of #1338 (seven dates). An *onset* is a click after at least 120 s of silence on
that tag, followed by at least 20 clicks in 60 s, and more than 600 s from any click both tags list.

**World A, a tagged maker.** Take an onset of M and an onset of its partner L. Move them so that L starts 20 to 300 s after M (uniform,
and shorter than L's own silence). Copy M's clicks onto L's list from M's start until L's own first click. All clicks and pauses are
real, but the two dives need not have been simultaneous.

**World B, a third whale.** Take an onset of each partner and an onset from a tag of another date. Copy the third train onto both lists
until each whale's own first click. Neither partner made it, so the right answer is no name.

**World 0.** No copying. There should be no shared stretch.

**Listing errors.** Each list misses 1% of clicks at random. Copies move by 0.1 ms (SD) and are delayed by up to 0.15 s. These
match the 12 real stretches on these pairs (about 0.7% missed, 0.05 to 0.4 ms).

**Score.** Every onset combination within a pair, two draws. World A: share right among the named, with a 95% interval from resampling
the seven dates. World B: share of stretches given a name.

| Question | Yes if | 
| --- | --- |
| Does it name the right one of two tagged whales? | At least 95% right, lower limit at least 90%, and at least half of stretches named |
| Does it stay silent for a third whale? | At most 10% named |

**No vote.** 5% missed; copying that starts mid-train; each date; and the share named beside the 8 of 12 on real stretches.

**Expected.** World A should pass, since the rule was built for it. World B should fail: a third train goes on longer on the list of
whichever whale starts later, so that whale should be named.

**Seen before.** All results of #1338, the edges of the 12 real stretches, and their missed clicks and jitter. No made-up case was scored.

**Limit.** Real double listing may be messier than a copy. Passing world A does not prove the rule on real close pairs.

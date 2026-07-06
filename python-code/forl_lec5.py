# -*- coding: utf-8 -*-
"""FoRL-Lec5.ipynb

Google Colabで実行することを想定した，第五回講義用のPython演習です．

テーマ：
- 大数の法則：標本平均が真の期待値に近づく様子を見る
- 中心極限定理：正規化した標本平均の分布を見る
- Hoeffdingの不等式：有限サンプルでの誤差確率を評価する
- Union Bound：複数の推定を同時に保証する
- MDPの遷移確率推定とA/Bテストへの応用
"""

import math
from dataclasses import dataclass
from statistics import NormalDist

import matplotlib.pyplot as plt
import numpy as np


np.set_printoptions(precision=3, suppress=True)

plt.rcParams["figure.figsize"] = (8, 4)
plt.rcParams["axes.grid"] = True

rng = np.random.default_rng(5)


"""# 1. 大数の法則：標本平均は期待値に近づく"""

# 歪んだサイコロを考える．
# サイコロの目 X の期待値 E[X] は，確率分布がわかっていれば厳密に計算できる．
faces = np.arange(1, 7)
prob = np.array([0.05, 0.10, 0.15, 0.20, 0.25, 0.25])
true_mean = np.sum(faces * prob)
true_var = np.sum((faces - true_mean) ** 2 * prob)

print("歪んだサイコロの確率分布:", prob)
print(f"真の期待値 E[X] = {true_mean:.3f}")
print(f"真の分散 Var[X] = {true_var:.3f}")

# N回サンプルして，標本平均の推移を見てみよう．
N_max = 3000
samples = rng.choice(faces, size=N_max, p=prob)
running_mean = np.cumsum(samples) / np.arange(1, N_max + 1)

plt.figure()
plt.plot(running_mean, label="Sample mean")
plt.axhline(true_mean, color="black", linestyle="--", label="True mean")
plt.xlabel("Number of samples N")
plt.ylabel("Sample mean")
plt.title("Law of Large Numbers")
plt.legend()
plt.show()


"""# 2. 中心極限定理：正規化すると標準正規分布に近づく"""

# ベルヌーイ分布 X ~ Bernoulli(p) で中心極限定理を確認する．
# Z_N = sqrt(N) (mean - p) / sqrt(p(1-p)) が，Nが大きいと標準正規分布に近づく．
p = 0.30
sigma = math.sqrt(p * (1 - p))
num_trials = 20000
N_list = [1, 5, 30, 100]

x = np.linspace(-4, 4, 400)
standard_normal_pdf = np.exp(-(x**2) / 2) / math.sqrt(2 * math.pi)

fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True, sharey=False)
axes = axes.ravel()

for ax, N in zip(axes, N_list):
    bernoulli_samples = rng.binomial(1, p, size=(num_trials, N))
    sample_means = bernoulli_samples.mean(axis=1)
    z_values = math.sqrt(N) * (sample_means - p) / sigma

    ax.hist(z_values, bins=40, density=True, alpha=0.65, label=r"$Z_N$")
    ax.plot(x, standard_normal_pdf, color="black", linewidth=2, label=r"$N(0,1)$")
    ax.set_title(f"N = {N}")
    ax.set_xlim(-4, 4)
    ax.legend()

fig.suptitle("Central Limit Theorem")
fig.supxlabel(r"$Z_N$")
fig.supylabel("Density")
plt.tight_layout()
plt.show()


"""# MDPの遷移確率をサンプルから推定してみよう
以下ではMDPの遷移確率の推定を通じて，Hoeffdingの不等式の威力を確認する．
Union Boundの効果が見えやすいように，状態数と行動数がやや大きいランダムなMDPを作る．
"""


@dataclass
class TabularSimulator:
    S: int
    A: int
    P: np.ndarray  # shape = (S, A, S)


def make_random_simulator(
    S: int = 30,
    A: int = 10,
    rng: np.random.Generator = rng,
) -> TabularSimulator:
    """大きめの表形式MDPのシミュレータをランダムに作る．報酬は今回は使わない．"""
    # 各(s, a)について，次状態分布P(.|s,a)をDirichlet分布からランダム生成する．
    # alpha < 1 にすると，確率が少数の次状態にやや集中し，推定誤差が見えやすい．
    P = rng.dirichlet(alpha=np.full(S, 0.5), size=(S, A))

    # 後のCLT/Hoeffdingの単一遷移の例で使う P(0|0,0) が極端に小さいと図が読みにくいので，
    # この1行だけは P(0|0,0)=0.7 になるように調整しておく．
    P[0, 0] = rng.dirichlet(alpha=np.full(S, 0.5))
    P[0, 0] = 0.3 * P[0, 0] / (1 - P[0, 0, 0])
    P[0, 0, 0] = 0.7

    assert np.allclose(P.sum(axis=2), 1.0)
    S, A, _ = P.shape
    return TabularSimulator(S=S, A=A, P=P)


def estimate_transition_matrix(
    simulator: TabularSimulator,
    N: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """各(s, a)についてN個の次状態を集め，経験分布でPを推定する．"""
    P_hat = np.zeros_like(simulator.P)

    for s in range(simulator.S):
        for a in range(simulator.A):
            counts = rng.multinomial(N, simulator.P[s, a])
            P_hat[s, a] = counts / N

    return P_hat


simulator = make_random_simulator()
print(f"状態数 S = {simulator.S}, 行動数 A = {simulator.A}")
print(f"遷移確率の総数 S*A*S = {simulator.S * simulator.A * simulator.S}")
print("真の遷移確率 P[0, 0, :] =", simulator.P[0, 0])

N = 100
P_hat = estimate_transition_matrix(simulator, N, rng)
print(f"N={N}個ずつサンプルした推定値 P_hat[0, 0, :] =", P_hat[0, 0])
print("推定誤差 P_hat[0, 0, :] - P[0, 0, :] =", P_hat[0, 0] - simulator.P[0, 0])


"""# 3. 中心極限定理を使って信頼区間を確認しよう．
"""

# 固定した (s, a, s') について，X_i = 1[s'_i = s'] はベルヌーイ確率変数．
# CLTを使うと，hat_P ± 1.96 sqrt(hat_P(1-hat_P)/N) が95%信頼区間になる．
# ただしCLTは大きいNでの近似なので，Nが小さいと95%信頼区間としてはズレることがある．

s = 0
a = 0
next_s = 0
confidence_level = 0.95
true_p = simulator.P[s, a, next_s]
z = NormalDist().inv_cdf(1 - (1 - confidence_level) / 2)

print(f"推定したい遷移確率: P(s'={next_s} | s={s}, a={a}) = {true_p:.3f}")

N_values = [5, 1000]
num_seeds = 5000
num_plot = 40

fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)

for ax, N in zip(axes, N_values):
    # 1つの seed では，固定した (s, a) から次状態をN回サンプルする．
    # その中で next_s が何回出たかを数え，hat_P(s'|s,a) = count / N で推定する．
    # seedを変えて同じ実験を繰り返し，各信頼区間が真のP(s'|s, a)を含むかを見る．
    counts = rng.binomial(N, true_p, size=num_seeds)
    p_hat = counts / N
    standard_error = np.sqrt(p_hat * (1 - p_hat) / N)
    lower = np.clip(p_hat - z * standard_error, 0.0, 1.0)
    upper = np.clip(p_hat + z * standard_error, 0.0, 1.0)
    covered = (lower <= true_p) & (true_p <= upper)
    coverage = covered.mean()

    # 図では，最初の num_plot 個のseedだけを表示する．
    for idx in range(num_plot):
        color = "tab:blue" if covered[idx] else "tab:red"
        ax.errorbar(
            p_hat[idx],
            idx,
            xerr=[[p_hat[idx] - lower[idx]], [upper[idx] - p_hat[idx]]],
            fmt="o",
            color=color,
            ecolor=color,
            capsize=3,
            markersize=4,
        )

    ax.plot([], [], "o", color="tab:blue", label="Covers true P")
    ax.plot([], [], "o", color="tab:red", label="Misses true P")
    ax.axvline(true_p, color="black", linestyle="--", label="True probability")
    ax.set_xlim(-0.1, 1.1)
    ax.set_xlabel(r"$\hat{P}(s'|s,a)$")
    ax.set_title(f"N={N}, coverage={coverage:.3f}")
    ax.legend()

axes[0].set_ylabel("Seed index")
fig.suptitle("CLT 95% Confidence Intervals")
plt.tight_layout()
plt.show()



"""## 4. Hoeffdingの不等式を使って信頼区間を確認しよう．上の図では，Nが大きいとき（$N=1000$）はCLTによる信頼区間は実際に95%の確率で真の確率を含んでいるが，Nが小さいとき（$N=5$）はCLTによる信頼区間は80%程度しか真の確率を含んでいないことがわかる．このように，CLTは大きいNでの近似なので，Nが小さいときには信頼区間としてはズレることがある．


"""

# 一方，Hoeffdingの不等式は有限サンプルでも使える．
# 固定した (s, a, s') に対して，
#
#   P(|hat_P(s'|s,a) - P(s'|s,a)| >= eps) <= 2 exp(-2 N eps^2)
#
# なので，delta = 0.05 とすると，確率95%以上で
#
#   |hat_P(s'|s,a) - P(s'|s,a)| < sqrt(log(2/delta) / (2N))
#
# が成り立つ．つまり，次をHoeffdingによる95%信頼区間として使える：
#
#   hat_P(s'|s,a) ± sqrt(log(2/delta) / (2N))

delta = 0.05
N_values = [5, 1000]
num_seeds = 5000
num_plot = 40

fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)

for ax, N in zip(axes, N_values):
    # 各seedでは，固定した (s, a) からN回サンプルして，
    # next_s が出た割合を hat_P(s'|s,a) として推定する．
    counts = rng.binomial(N, true_p, size=num_seeds)
    p_hat = counts / N

    # Hoeffdingの半径は，推定値 p_hat には依存せず，Nとdeltaだけで決まる．
    radius = math.sqrt(math.log(2 / delta) / (2 * N))
    lower = np.clip(p_hat - radius, 0.0, 1.0)
    upper = np.clip(p_hat + radius, 0.0, 1.0)
    covered = (lower <= true_p) & (true_p <= upper)
    coverage = covered.mean()

    # CLTの図と同じく，最初の num_plot 個のseedだけを表示する．
    for idx in range(num_plot):
        color = "tab:blue" if covered[idx] else "tab:red"
        ax.errorbar(
            p_hat[idx],
            idx,
            xerr=[[p_hat[idx] - lower[idx]], [upper[idx] - p_hat[idx]]],
            fmt="o",
            color=color,
            ecolor=color,
            capsize=3,
            markersize=4,
        )

    ax.plot([], [], "o", color="tab:blue", label="Covers true P")
    ax.plot([], [], "o", color="tab:red", label="Misses true P")
    ax.axvline(true_p, color="black", linestyle="--", label="True probability")
    ax.set_xlim(0, 1)
    ax.set_xlabel(r"$\hat{P}(s'|s,a)$")
    ax.set_title(f"N={N}, radius={radius:.3f}, coverage={coverage:.3f}")
    ax.legend()

axes[0].set_ylabel("Seed index")
fig.suptitle("Hoeffding 95% Confidence Intervals")
plt.tight_layout()
plt.show()


"""## 5. Union Boundを使って複数の推定を同時に保証する

"""

# ここまでは，固定した1つの (s, a, s') に対して信頼区間を考えた．
# しかしMDPの遷移確率を推定するときは，すべての (s, a, s') について同時に
#
#   |hat_P(s'|s,a) - P(s'|s,a)| <= epsilon
#
# となってほしい．
#
# 固定した1つの (s, a, s') に対するHoeffding半径は
#
#   sqrt(log(2/delta) / (2N))
#
# だった．これを全ての推定にそのまま使うと，どれか1つが外れる確率が大きくなる．
# Union Boundを使うと，事象の数 num_events = S*A*S だけdeltaを分配して，
#
#   sqrt(log(2*num_events/delta) / (2N))
#
# を使えば，全ての (s, a, s') を同時に確率 1-delta 以上で保証できる．

delta = 0.05
N = 200
num_seeds = 2000
num_events = simulator.S * simulator.A * simulator.S

single_radius = math.sqrt(math.log(2 / delta) / (2 * N))
union_radius = math.sqrt(math.log(2 * num_events / delta) / (2 * N))

max_errors = np.zeros(num_seeds)

for seed_idx in range(num_seeds):
    # 1つのseedでは，各(s, a)からN回ずつ次状態をサンプルして，P全体を推定する．
    # その後，すべての(s, a, s')について最大推定誤差を計算する．
    P_hat = estimate_transition_matrix(simulator, N, rng)
    max_errors[seed_idx] = np.max(np.abs(P_hat - simulator.P))

single_coverage = np.mean(max_errors <= single_radius)
union_coverage = np.mean(max_errors <= union_radius)

print(f"同時に保証したい遷移確率の個数 S*A*S = {num_events}")
print(f"各(s, a)からのサンプル数 N = {N}")
print(f"1つの遷移確率だけを保証するHoeffding半径: {single_radius:.3f}")
print(f"Union Boundで全ての遷移確率を同時保証する半径: {union_radius:.3f}")
print(f"1つ用の半径で，全ての遷移確率を同時に含められた割合: {single_coverage:.3f}")
print(f"Union Boundの半径で，全ての遷移確率を同時に含められた割合: {union_coverage:.3f}")

# このヒストグラムでは，1つのseedごとに「全ての(s, a, s')における最大推定誤差」を1つ計算している．
# 横軸はその最大推定誤差，縦軸はその大きさの最大推定誤差が出たseedの個数．
# 赤線は1つの遷移確率だけを保証する半径，青線はUnion Boundで全てを同時保証する半径を表す．
plt.figure(figsize=(8, 4))
plt.hist(
    max_errors,
    bins=35,
    alpha=0.75,
    density=False,
    label="Seeds",
)
plt.axvline(single_radius, color="tab:red", linestyle="--", label="Radius for one transition")
plt.axvline(union_radius, color="tab:blue", linestyle="--", label="Radius for all transitions")
plt.xlabel(r"$\max_{s,a,s'} |\hat{P}(s'|s,a)-P(s'|s,a)|$")
plt.ylabel("Number of seeds")
plt.title("Maximum estimation error over all transition probabilities")
plt.legend()
plt.show()

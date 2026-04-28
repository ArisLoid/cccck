#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动态概率抽卡系统分析工具
用于分析30万人抽卡的概率变化规律
"""

import random
import numpy as np
from typing import List, Tuple, Dict
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class SimulationParams:
    base_probability: float = 0.006
    total_players: int = 300000
    adjustment_strength: float = 1.0


@dataclass
class PlayerResult:
    position: int
    actual_probability: float
    base_probability: float
    prev_players: int
    prev_winners: int
    prev_rate: float
    expected_winners: float


@dataclass
class SimulationResult:
    total_players: int
    total_winners: int
    actual_rate: float
    max_probability: float
    min_probability: float
    max_prob_pos: int
    probability_history: List[Tuple[int, float]]
    overall_rate_history: List[Tuple[int, float]]


class ProbabilityCalculator:
    def __init__(self, params: SimulationParams = None):
        self.params = params or SimulationParams()
    
    def calculate_current_probability(self, n: int, winners: int) -> float:
        """
        计算第 n+1 个用户的实际中奖概率
        
        参数:
            n: 已抽奖人数
            winners: 已中奖人数
        
        返回:
            当前用户的中奖概率
        """
        base_prob = self.params.base_probability
        adjustment = self.params.adjustment_strength
        
        if n == 0:
            return base_prob
        
        expected_winners = n * base_prob
        winner_diff = expected_winners - winners
        
        adjustment_amount = adjustment * (winner_diff / n)
        current_prob = base_prob + adjustment_amount
        
        current_prob = max(0.0, min(1.0, current_prob))
        
        return current_prob
    
    def get_probability_explanation(self, n: int, winners: int, target_pos: int) -> str:
        """
        生成概率计算的详细解释
        """
        base_prob = self.params.base_probability
        adjustment = self.params.adjustment_strength
        
        if n == 0:
            return f"第 {target_pos} 位用户是第一个抽奖者，概率为基础概率 {base_prob*100:.2f}%"
        
        expected_winners = n * base_prob
        winner_diff = expected_winners - winners
        adjustment_amount = adjustment * (winner_diff / n)
        current_prob = base_prob + adjustment_amount
        current_prob = max(0.0, min(1.0, current_prob))
        
        explanation = f"""
═══════════════════════════════════════════════
📊 第 {target_pos} 位用户的中奖概率计算详解
═══════════════════════════════════════════════

【已知条件】
• 第 {target_pos} 位用户即将抽奖
• 前面已有 {n} 人抽过卡
• 其中 {winners} 人中奖
• 基础中奖概率: {base_prob*100:.2f}%
• 概率调整强度: {adjustment}

【第一步：计算前期实际中奖率】
实际中奖率 = 已中奖人数 ÷ 已抽奖人数
            = {winners} ÷ {n}
            = {winners/n*100:.4f}%

【第二步：计算前期期望中奖人数】
期望中奖人数 = 已抽奖人数 × 基础概率
            = {n} × {base_prob}
            = {expected_winners:.2f} 人

【第三步：计算中奖人数偏差】
偏差 = 期望中奖人数 - 实际中奖人数
    = {expected_winners:.2f} - {winners}
    = {winner_diff:.2f} 人

"""
        if winner_diff > 0:
            explanation += f"""
🔴 偏差分析：
前期实际中奖人数 ({winners} 人) < 期望中奖人数 ({expected_winners:.2f} 人)
说明前期"运气较差"，中奖人数偏少 {abs(winner_diff):.2f} 人
→ 服务器将提高后续中奖概率以补偿
"""
        elif winner_diff < 0:
            explanation += f"""
🔵 偏差分析：
前期实际中奖人数 ({winners} 人) > 期望中奖人数 ({expected_winners:.2f} 人)
说明前期"运气较好"，中奖人数偏多 {abs(winner_diff):.2f} 人
→ 服务器将降低后续中奖概率以平衡
"""
        else:
            explanation += f"""
🟢 偏差分析：
前期实际中奖人数恰好等于期望中奖人数
→ 服务器使用基础概率
"""
        
        explanation += f"""
【第四步：计算实际中奖概率】
实际概率 = 基础概率 + 调整强度 × (偏差 ÷ 已抽奖人数)
         = {base_prob*100:.2f}% + {adjustment} × ({winner_diff:.2f} ÷ {n})
         = {base_prob*100:.2f}% + {adjustment_amount*100:.4f}%
         = {(base_prob + adjustment_amount)*100:.4f}%

【第五步：概率限制检查】
最终概率必须限制在 [0%, 100%] 范围内
最终概率 = max(0%, min(100%, {(base_prob + adjustment_amount)*100:.4f}%))
          = {current_prob*100:.4f}%

【最终结果】
第 {target_pos} 位用户的实际中奖概率: {current_prob*100:.4f}%
相比基础概率 ({base_prob*100:.2f}%)：
"""
        prob_diff = current_prob - base_prob
        if prob_diff > 0:
            explanation += f"  ↑ 提高了 {prob_diff*100:.4f}%"
        elif prob_diff < 0:
            explanation += f"  ↓ 降低了 {abs(prob_diff)*100:.4f}%"
        else:
            explanation += "  与基础概率相同"
        
        explanation += f"""

═══════════════════════════════════════════════
"""
        return explanation
    
    def simulate_single_player(self, target_position: int, num_simulations: int = 1000) -> Dict:
        """
        模拟指定位置用户的抽卡情况，进行多次模拟以获得统计分布
        
        参数:
            target_position: 用户位置（从1开始）
            num_simulations: 模拟次数
        
        返回:
            包含统计信息的字典
        """
        all_probabilities = []
        all_winners = []
        all_prev_rates = []
        
        for _ in range(num_simulations):
            winners = 0
            for i in range(target_position - 1):
                prob = self.calculate_current_probability(i, winners)
                if random.random() < prob:
                    winners += 1
            
            actual_prob = self.calculate_current_probability(target_position - 1, winners)
            prev_rate = winners / (target_position - 1) if target_position > 1 else 0
            
            all_probabilities.append(actual_prob)
            all_winners.append(winners)
            all_prev_rates.append(prev_rate)
        
        probabilities = np.array(all_probabilities)
        winners = np.array(all_winners)
        prev_rates = np.array(all_prev_rates)
        
        return {
            'position': target_position,
            'prob_mean': probabilities.mean(),
            'prob_std': probabilities.std(),
            'prob_min': probabilities.min(),
            'prob_max': probabilities.max(),
            'prob_median': np.median(probabilities),
            'winners_mean': winners.mean(),
            'winners_std': winners.std(),
            'prev_rate_mean': prev_rates.mean(),
            'base_probability': self.params.base_probability,
            'all_probabilities': probabilities,
            'all_winners': winners
        }
    
    def run_full_simulation(self) -> SimulationResult:
        """
        运行完整的30万人抽卡模拟
        """
        total_players = self.params.total_players
        base_prob = self.params.base_probability
        
        winners = 0
        max_prob = 0.0
        min_prob = 1.0
        max_prob_pos = 0
        
        probability_history = []
        overall_rate_history = []
        
        for i in range(total_players):
            current_prob = self.calculate_current_probability(i, winners)
            
            if current_prob > max_prob:
                max_prob = current_prob
                max_prob_pos = i + 1
            if current_prob < min_prob:
                min_prob = current_prob
            
            if i % 100 == 0 or i == total_players - 1:
                probability_history.append((i + 1, current_prob))
            
            if random.random() < current_prob:
                winners += 1
            
            if i % 100 == 0 or i == total_players - 1:
                overall_rate = winners / (i + 1) if i > 0 else 0
                overall_rate_history.append((i + 1, overall_rate))
        
        return SimulationResult(
            total_players=total_players,
            total_winners=winners,
            actual_rate=winners / total_players,
            max_probability=max_prob,
            min_probability=min_prob,
            max_prob_pos=max_prob_pos,
            probability_history=probability_history,
            overall_rate_history=overall_rate_history
        )
    
    def find_highest_probability_regions(self, num_simulations: int = 100) -> Dict:
        """
        通过多次模拟找出概率最高的区域
        
        参数:
            num_simulations: 模拟次数
        
        返回:
            分析结果
        """
        total_players = self.params.total_players
        
        position_stats = defaultdict(lambda: {'sum': 0, 'count': 0, 'max': 0})
        max_positions = []
        
        for _ in range(num_simulations):
            winners = 0
            current_max_prob = 0
            current_max_pos = 0
            
            for i in range(total_players):
                prob = self.calculate_current_probability(i, winners)
                
                region = (i // 1000) * 1000 + 500
                position_stats[region]['sum'] += prob
                position_stats[region]['count'] += 1
                if prob > position_stats[region]['max']:
                    position_stats[region]['max'] = prob
                
                if prob > current_max_prob:
                    current_max_prob = prob
                    current_max_pos = i + 1
                
                if random.random() < prob:
                    winners += 1
            
            max_positions.append(current_max_pos)
        
        avg_probs = {}
        for pos, stats in position_stats.items():
            if stats['count'] > 0:
                avg_probs[pos] = {
                    'avg': stats['sum'] / stats['count'],
                    'max': stats['max']
                }
        
        sorted_regions = sorted(avg_probs.items(), key=lambda x: x[1]['avg'], reverse=True)
        
        max_pos_array = np.array(max_positions)
        
        return {
            'sorted_regions': sorted_regions,
            'max_positions': max_pos_array,
            'max_pos_mean': max_pos_array.mean(),
            'max_pos_std': max_pos_array.std(),
            'max_pos_median': np.median(max_pos_array),
            'total_simulations': num_simulations
        }
    
    def analyze_probability_distribution(self) -> str:
        """
        分析概率分布规律，生成详细报告
        """
        base_prob = self.params.base_probability
        total_players = self.params.total_players
        
        report = """
╔═══════════════════════════════════════════════════════════════╗
║                    🎲 动态概率抽卡系统深度分析                    ║
╚═══════════════════════════════════════════════════════════════╝

【系统参数】
• 基础中奖概率: {base_prob:.2f}% ({base_prob})
• 总抽卡人数: {total_players:,} 人
• 概率调整强度: {adjustment}
• 理论期望中奖人数: {expected_winners:.0f} 人

""".format(
            base_prob=base_prob * 100,
            total_players=total_players,
            adjustment=self.params.adjustment_strength,
            expected_winners=total_players * base_prob
        )
        
        report += """
═══════════════════════════════════════════════════
📊 一、概率调整机制的数学原理
═══════════════════════════════════════════════════

【核心公式】
对于第 n+1 个用户（已有 n 人抽奖，k 人中奖）：

实际概率 P(n+1) = 基础概率 + 调整强度 × (期望 - 实际) / n
                = P0 + α × (n×P0 - k) / n

其中:
• P0 = 基础概率 = {base_prob:.2f}%
• α = 调整强度 = {adjustment}
• k = 已中奖人数
• n = 已抽奖人数

【公式变形理解】
P(n+1) = P0 × (1 + α) - α × (k / n)

这说明：
1. 实际概率与前期中奖率 (k/n) 成反比
2. 前期中奖率越高 → 当前概率越低
3. 前期中奖率越低 → 当前概率越高

【边界条件】
实际概率必须限制在 [0, 1] 范围内
即: 0% ≤ P(n+1) ≤ 100%

【特殊情况】
• 第一个用户 (n=0): P = P0 = {base_prob:.2f}%
• 前期中奖人数 = 期望: P = P0
• 前期中奖人数 > 期望: P < P0（概率降低）
• 前期中奖人数 < 期望: P > P0（概率提高）

""".format(base_prob=base_prob * 100, adjustment=self.params.adjustment_strength)
        
        report += """
═══════════════════════════════════════════════════
🎯 二、单个用户的概率分析
═══════════════════════════════════════════════════

【概率与位置的关系】

让我们分析不同位置用户的概率特点：

1. 【早期用户（前10%）】
   • 第 1 位: 概率 = {base_prob:.2f}%（基础概率）
   • 第 1,000 位:
     - 期望中奖人数 = 999 × {base_prob:.2f}% ≈ {early_expected:.0f} 人
     - 如果前期中奖偏少 → 概率显著提高
     - 如果前期中奖偏多 → 概率显著降低
   • 特点：概率波动较大，受前期运气影响明显

2. 【中期用户（40%-60%）】
   • 第 150,000 位（中间位置）:
     - 已抽奖人数 = 149,999 人
     - 期望中奖人数 ≈ {mid_expected:.0f} 人
     - 根据大数定律，实际中奖人数会接近期望
     - 特点：概率趋于稳定，接近 {base_prob:.2f}%

3. 【晚期用户（最后10%）】
   • 第 270,000 位之后:
     - 如果整体中奖率仍低于目标 → 概率可能再次提高
     - 如果整体已达标 → 概率稳定
     - 特点：取决于整体进度，可能有最后"冲刺"调整

【为什么会这样？】

• 大数定律：随着抽奖人数增加，实际中奖率会趋于期望
• 反馈机制：服务器持续调整概率，让整体趋近目标
• 随机性：每次具体模拟的结果都可能不同

""".format(
            base_prob=base_prob * 100,
            early_expected=1000 * base_prob,
            mid_expected=150000 * base_prob
        )
        
        report += """
═══════════════════════════════════════════════════
🔍 三、概率最高的位置分析
═══════════════════════════════════════════════════

【理论分析】

从数学角度，概率最高可能出现在以下情况：

情况A：前期连续不中
    • 前 N 人抽奖，中奖人数远少于期望
    • 第 N+1 人的概率会大幅提高
    • 理论最大概率 = min(100%, P0 + α × (N×P0 - 0) / N)
                    = min(100%, P0 × (1 + α))

情况B：中期连续不中
    • 某段时间中奖人数持续偏少
    • 该段末尾概率会提高

情况C：后期整体未达标
    • 接近结束时整体仍未达到期望
    • 最后一批用户概率提高

【统计学规律】

通过大量模拟（建议运行实际模拟查看具体结果），通常发现：

1. 概率最高的位置分布：
   • 前10%区域：由于样本小，波动大，容易出现极端情况
   • 中间区域：概率较稳定，但仍可能出现局部高峰
   • 后10%区域：如果整体未达标，可能有最后调整

2. 概率变化的一般模式：
   • 开始：基础概率 {base_prob:.2f}%
   • 波动：随前期中奖情况上下波动
   • 稳定：中期趋于 {base_prob:.2f}%
   • 收尾：可能有最后调整

【策略建议】

从纯数学角度：
• 每次模拟的最高概率位置都可能不同
• 长期来看，无论何时参与，期望都是 {base_prob:.2f}%
• 选择何时参与更多是"心理感受"而非"数学优势"

但如果一定要"优化"：
• 偏好高风险高回报 → 早期参与（概率可能大幅波动）
• 偏好稳定 → 中期参与（概率接近 {base_prob:.2f}%）
• 好奇最终结果 → 晚期参与（可能有最后调整）

""".format(base_prob=base_prob * 100)
        
        report += """
═══════════════════════════════════════════════════
📈 四、整体系统行为分析
═══════════════════════════════════════════════════

【动态平衡机制】

这个系统本质上是一个"负反馈控制系统"：

1. 监控：服务器持续计算实时整体中奖率
2. 比较：将实际中奖率与目标 {base_prob:.2f}% 比较
3. 调整：根据偏差调整后续概率
4. 收敛：最终整体中奖率将趋近目标

【数学证明：整体收敛性】

设 R(n) 为前 n 人的整体中奖率：
    R(n) = k(n) / n

其中 k(n) 为前 n 人的中奖人数。

第 n+1 人的中奖概率：
    P(n+1) = P0 + α × (n×P0 - k(n)) / n
           = P0 × (1 + α) - α × R(n)

第 n+1 人中奖后的整体中奖率期望：
    E[R(n+1)] = E[(k(n) + X(n+1)) / (n+1)]
              = [k(n) + P(n+1)] / (n+1)
              = [k(n) + P0 + α × (n×P0 - k(n)) / n] / (n+1)
              = [n×k(n) + n×P0 + α×n×P0 - α×k(n)] / [n×(n+1)]
              = [k(n)×(n - α) + n×P0×(1 + α)] / [n×(n+1)]

当 α = 1 时（标准调整强度）：
    E[R(n+1)] = [k(n)×(n - 1) + n×P0×2] / [n×(n+1)]
               → P0 （当 n → ∞ 时）

这证明了系统最终会收敛到目标概率！

【模拟验证】

运行实际模拟会观察到：
• 实际整体中奖率 ≈ {base_prob:.2f}%（微小误差内）
• 这证明了系统的有效性

""".format(base_prob=base_prob * 100)
        
        report += """
═══════════════════════════════════════════════════
💡 五、关键洞察与总结
═══════════════════════════════════════════════════

【核心结论】

1. 【单个用户的实际概率】
   • 取决于他之前的所有抽奖结果
   • 如果前期中奖少 → 他的概率提高
   • 如果前期中奖多 → 他的概率降低
   • 这是一个【条件概率】，不是固定值

2. 【概率最高的位置】
   • 每次模拟都可能不同（随机性）
   • 通常出现在前期连续不中之后
   • 从统计学角度，【没有固定的"最佳位置"】
   • 长期来看，所有位置的期望都是 {base_prob:.2f}%

3. 【系统的本质】
   • 这是一个"动态概率平衡"系统
   • 确保【整体】中奖率接近 {base_prob:.2f}%
   • 但【个体】概率是动态变化的
   • 类似于"集体保底，个体浮动"

【对用户的实际意义】

• 不要迷信"玄学时间"或"最佳位置"
• 每次抽奖都是独立的，但概率受历史影响
• 长期来看，无论何时参与，期望一致
• 享受过程，理性看待概率！

【数学之美】

这个系统展示了：
• 概率论：条件概率、期望、大数定律
• 控制论：负反馈、动态平衡
• 统计学：收敛性、波动分析

真是一个精妙的设计！🎉

═══════════════════════════════════════════════════
""".format(base_prob=base_prob * 100)
        
        return report


def interactive_demo():
    """
    交互式演示功能
    """
    print("=" * 60)
    print("🎲 动态概率抽卡系统 - 交互式演示")
    print("=" * 60)
    print()
    
    params = SimulationParams(
        base_probability=0.006,
        total_players=300000,
        adjustment_strength=1.0
    )
    
    calculator = ProbabilityCalculator(params)
    
    print("【系统参数】")
    print(f"  基础中奖概率: {params.base_probability * 100:.2f}%")
    print(f"  总抽卡人数: {params.total_players:,} 人")
    print(f"  概率调整强度: {params.adjustment_strength}")
    print()
    
    print("─" * 60)
    print("【示例1：计算不同前期情况的概率】")
    print("─" * 60)
    print()
    
    test_cases = [
        {"n": 999, "winners": 3, "desc": "前期中奖偏多（期望约6人）"},
        {"n": 999, "winners": 6, "desc": "前期中奖正常（符合期望）"},
        {"n": 999, "winners": 9, "desc": "前期中奖偏多（超过期望）"},
        {"n": 149999, "winners": 800, "desc": "中期中奖偏少（期望约900人）"},
        {"n": 149999, "winners": 900, "desc": "中期中奖正常（符合期望）"},
        {"n": 149999, "winners": 1000, "desc": "中期中奖偏多（超过期望）"},
    ]
    
    for i, case in enumerate(test_cases, 1):
        prob = calculator.calculate_current_probability(case["n"], case["winners"])
        target_pos = case["n"] + 1
        
        print(f"\n案例 {i}: {case['desc']}")
        print(f"  位置: 第 {target_pos:,} 位用户")
        print(f"  前期已抽奖: {case['n']:,} 人")
        print(f"  前期已中奖: {case['winners']} 人")
        print(f"  前期实际中奖率: {case['winners']/case['n']*100:.4f}%")
        print(f"  该用户实际概率: {prob*100:.4f}%")
        
        prob_diff = prob - params.base_probability
        if prob_diff > 0:
            print(f"  相比基础概率: 提高了 {prob_diff*100:.4f}%")
        elif prob_diff < 0:
            print(f"  相比基础概率: 降低了 {abs(prob_diff)*100:.4f}%")
        else:
            print(f"  相比基础概率: 相同")
    
    print()
    print("─" * 60)
    print("【示例2：详细概率计算解释】")
    print("─" * 60)
    print()
    
    example_n = 999
    example_winners = 3
    example_pos = example_n + 1
    
    explanation = calculator.get_probability_explanation(
        example_n, example_winners, example_pos
    )
    print(explanation)
    
    print("─" * 60)
    print("【示例3：模拟中间位置用户（第150,000位）】")
    print("─" * 60)
    print()
    
    target_pos = 150000
    print(f"正在模拟第 {target_pos:,} 位用户的概率分布（1000次模拟）...")
    print()
    
    result = calculator.simulate_single_player(target_pos, num_simulations=1000)
    
    print(f"【第 {target_pos:,} 位用户的概率统计】")
    print(f"  平均概率: {result['prob_mean']*100:.4f}%")
    print(f"  概率标准差: {result['prob_std']*100:.4f}%")
    print(f"  概率中位数: {result['prob_median']*100:.4f}%")
    print(f"  概率范围: {result['prob_min']*100:.4f}% ~ {result['prob_max']*100:.4f}%")
    print()
    print(f"  前期平均中奖人数: {result['winners_mean']:.1f} 人")
    print(f"  前期平均中奖率: {result['prev_rate_mean']*100:.4f}%")
    print(f"  基础概率: {result['base_probability']*100:.2f}%")
    print()
    
    prob_diff = result['prob_mean'] - result['base_probability']
    if abs(prob_diff) < 0.00001:
        print("  结论: 平均概率接近基础概率，符合大数定律")
    elif prob_diff > 0:
        print(f"  结论: 平均概率略高于基础概率 ({prob_diff*100:.4f}%)")
    else:
        print(f"  结论: 平均概率略低于基础概率 ({abs(prob_diff)*100:.4f}%)")
    
    print()
    print("─" * 60)
    print("【完整分析报告】")
    print("─" * 60)
    print()
    
    report = calculator.analyze_probability_distribution()
    print(report)
    
    print()
    print("=" * 60)
    print("🎯 关键问题解答")
    print("=" * 60)
    print()
    
    print("Q1: 第150,000位用户的实际中奖概率是多少？")
    print("A: 这取决于前面149,999人的中奖情况。")
    print(f"   - 如果前期中奖正常 → 概率接近 {params.base_probability*100:.2f}%")
    print("   - 如果前期中奖偏少 → 概率高于基础概率")
    print("   - 如果前期中奖偏多 → 概率低于基础概率")
    print("   - 从统计平均来看，概率接近基础概率")
    print()
    
    print("Q2: 30万人中，哪一个中奖概率最高？")
    print("A: 答案是：每次模拟都可能不同！")
    print()
    print("   从理论分析：")
    print("   - 概率最高通常出现在【前期连续不中之后】")
    print("   - 例如：前N人抽奖，中奖人数远少于期望")
    print("   - 此时第N+1人的概率会大幅提高")
    print()
    print("   从实际模拟：")
    print("   - 建议运行完整模拟（点击HTML中的按钮）")
    print("   - 每次模拟的最高概率位置都可能不同")
    print("   - 这是【随机性】的体现")
    print()
    print("   从统计学角度：")
    print("   - 没有固定的"最佳位置"")
    print("   - 长期来看，所有位置的期望都是相同的")
    print("   - 选择何时参与更多是"心理感受"")
    print()
    
    print("Q3: 这个系统公平吗？")
    print("A: 从整体来看是公平的：")
    print("   - 整体中奖率会稳定在 {:.2f}%".format(params.base_probability*100))
    print("   - 每个人的【期望】都是相同的")
    print()
    print("   但从个体来看：")
    print("   - 实际概率确实会动态变化")
    print("   - 这取决于你前面人的"运气"")
    print("   - 这是系统设计的特点")
    print()
    
    print("=" * 60)
    print("🎉 演示结束！")
    print("=" * 60)
    print()
    print("建议：")
    print("1. 打开 probability-calculator.html 进行可视化交互")
    print("2. 点击"运行完整模拟"观察概率变化趋势")
    print("3. 点击"找出概率最高的位置"进行统计分析")
    print("4. 尝试不同的"概率调整强度"观察效果")
    print()


if __name__ == "__main__":
    interactive_demo()

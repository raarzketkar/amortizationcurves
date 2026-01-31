import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
import pandas as pd
import math


def getMonthlyRate(annualROI):
    return annualROI / (12 * 100)

def calcEMI(principal, roi, years):
    r = getMonthlyRate(roi)
    n = years * 12
    if r == 0: return principal / n
    return principal * r * ((1 + r)**n) / (((1 + r)**n) - 1)

def simulateLoan(principal, roi, baseEMI, strategy, 
                 fixedPay=0, startExtra=0, stepPct=0):
    r = getMonthlyRate(roi)
    balance = principal
    totalInt = 0
    month = 0
    data = [(0, balance)]
    
    while balance > 1:
        month += 1
        
        # --- PAYMENT LOGIC ---
        if strategy == 'standard':
            pay = baseEMI
            
        elif strategy == 'fixed':
            pay = fixedPay
            
        elif strategy == 'balanced':
            # Start at fixed budget, then step up annually
            year = (month - 1) // 12
            pay = fixedPay * ((1 + stepPct / 100) ** year)
            
        # --- CALCULATION ---
        interest = balance * r
        totalInt += interest
        
        if (balance + interest) < pay:
            actualPay = balance + interest
            balance = 0
        else:
            actualPay = pay
            balance -= (actualPay - interest)
            
        data.append((month, balance))
        if month > 1200: break 

    return data, totalInt, month

# --- 2. THE OPTIMIZER (Goal Seeker) ---

def findBalancedStep(principal, roi, startBudget, targetMonths):
    # Loop from 0% to 100% step-up to find the match
    for step in range(0, 101, 1):
        _, _, months = simulateLoan(principal, roi, 0, 'balanced', fixedPay=startBudget, stepPct=step)
        if months <= targetMonths:
            return step
    return 100 

# --- 3. USER INPUTS ---
LOAN = 500000 
ROI = 9.5
STD_YEARS = 5 
GOAL_MONTHS = 36    
GOAL_BUDGET = 12000 

# --- 4. EXECUTION OF SCENARIOS ---

# A. Standard Plan 
stdEMI = calcEMI(LOAN, ROI, STD_YEARS)
lineStd, intStd, moStd = simulateLoan(LOAN, ROI, stdEMI, 'standard')

# B. Target Tenure (Aggressive)
r = getMonthlyRate(ROI)
emiFast = LOAN * r * ((1 + r)**GOAL_MONTHS) / (((1 + r)**GOAL_MONTHS) - 1)
lineFast, intFast, moFast = simulateLoan(LOAN, ROI, 0, 'fixed', fixedPay=emiFast)

# C. Target EMI (Conservative)
lineSlow, intSlow, moSlow = simulateLoan(LOAN, ROI, 0, 'fixed', fixedPay=GOAL_BUDGET)

# D. The Balanced Plan (Optimized)
bestStep = findBalancedStep(LOAN, ROI, GOAL_BUDGET, GOAL_MONTHS)
lineBest, intBest, moBest = simulateLoan(LOAN, ROI, 0, 'balanced', 
                                         fixedPay=GOAL_BUDGET, stepPct=bestStep)

# --- 5. PRINTING THE TABLE ---

# Create Data Dictionary
table_data = {
    "Metric": ["Initial Monthly Pay", "Tenure (Months)", "Total Interest Paid", "Total Cost (P+I)", "Step-Up Rate"],
    "Standard (5yr)": [f"₹{int(stdEMI)}", moStd, f"₹{int(intStd):,}", f"₹{int(LOAN+intStd):,}", "0%"],
    "Target Tenure (3yr)": [f"₹{int(emiFast)}", moFast, f"₹{int(intFast):,}", f"₹{int(LOAN+intFast):,}", "0%"],
    "Target EMI (Budget)": [f"₹{GOAL_BUDGET}", moSlow, f"₹{int(intSlow):,}", f"₹{int(LOAN+intSlow):,}", "0%"],
    "Balanced (Step-Up)": [f"₹{GOAL_BUDGET}", moBest, f"₹{int(intBest):,}", f"₹{int(LOAN+intBest):,}", f"{bestStep}%"]
}

# Create DataFrame
df = pd.DataFrame(table_data)

print("\n" + "="*80)
print(f"{'COMPARATIVE ANALYSIS: FINDING THE PERFECT LOAN STRATEGY':^80}")
print("="*80)
print(df.to_string(index=False, justify='center'))
print("-" * 80)

# --- 6. PRINTING THE CONCLUSION ---

savings_vs_slow = intSlow - intBest
diff_vs_fast_pay = emiFast - GOAL_BUDGET
premium_vs_fast_int = intBest - intFast

print(f"\n>> CONCLUSION: WHY THE 'BALANCED STEP-UP' PLAN IS BEST")
print(f"1. Solves the Entry Barrier:")
print(f"   To finish in {GOAL_MONTHS} months normally, you need to pay ₹{int(emiFast)}/month.")
print(f"   That is ₹{int(diff_vs_fast_pay)} higher than your current budget. This makes the aggressive plan impossible.")
print(f"   The Balanced Plan lets you start exactly at your limit of ₹{GOAL_BUDGET}.")

print(f"\n2. Solves the Interest Trap:")
print(f"   Paying your fixed budget (Target EMI) drags the loan to {moSlow} months.")
print(f"   By stepping up {bestStep}% annually, you finish {moSlow - moBest} months earlier and save ₹{int(savings_vs_slow):,} in interest.")

print(f"\n3. The Efficiency Trade-off:")
print(f"   You pay slightly more interest (₹{int(premium_vs_fast_int):,}) than the absolute fastest plan,")
print(f"   BUT you gain the ability to afford the loan today. It buys you 'Affordability'.")
print("="*80)

# --- LEGEND (Text Version for Reference) ---
print("\nGRAPH LEGEND:")
print("- Target Tenure (Aggressive): Dashed red line (fastest payoff)")
print("- Target EMI (Slow): Dash-dot green line (fixed budget, longest tenure)")
print(f"- Best Balanced ({bestStep}%): Dotted blue line (optimized step-up)")
print("- Standard Loan: Faint orange line (5-year EMI)")
print("- Adjusted Step-Up: Solid blue line (changes with slider)")
print("- Vertical Grid Lines: Faint gray dashed (every year)")
print("="*80)

# --- 7. PLOTTING THE GRAPH WITH SLIDER ---

fig, ax = plt.subplots(figsize=(10, 6))
plt.subplots_adjust(bottom=0.25, right=0.7)  # Make room for slider and right-side elements

def getXY(data): return zip(*data)

# Initial plots
line_fast, = ax.plot(*getXY(lineFast), color='#FF5733', linestyle='--', label=f'Target Tenure (Aggressive)')
line_slow, = ax.plot(*getXY(lineSlow), color='#33FF57', linestyle='-.', label=f'Target EMI (Slow)')
line_best_dotted, = ax.plot(*getXY(lineBest), color='#0044CC', linestyle=':', linewidth=2, label=f'Best Balanced ({bestStep}%) - Dotted')
line_std, = ax.plot(*getXY(lineStd), color="#D49828", alpha=0.2, label='Standard Loan')

# Placeholder for adjusted line
line_adjusted, = ax.plot([], [], color='#0044CC', linewidth=3, label='Adjusted Step-Up')

# Text for displaying info
info_text = ax.text(1.02, 0.98, '', transform=ax.transAxes, fontsize=8, verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

ax.set_title(f'Loan Strategy Comparison (Principal: {LOAN/100000}L)', fontsize=14)
ax.set_xlabel('Years')
ax.set_ylabel('Principal Balance')
ax.legend(loc='center left', bbox_to_anchor=(1, 0.5))
ax.grid(True, alpha=0.3)


max_months = max(moStd, moFast, moSlow, moBest)
for year in range(1, (max_months // 12) + 1):
    ax.axvline(year * 12, color='gray', alpha=0.2, linestyle='--')
# year xicks 
xticks_positions = [year * 12 for year in range(1, (max_months // 12) + 1)]
xticks_labels = [str(year) for year in range(1, (max_months // 12) + 1)]
ax.set_xticks(xticks_positions)
ax.set_xticklabels(xticks_labels)
#slider 
ax_slider = plt.axes([0.2, 0.1, 0.5, 0.03])  # [left, bottom, width, height]
slider = Slider(ax_slider, 'Step-Up %', 0, 100, valinit=bestStep, valstep=1)

def update(val):
    step = int(slider.val)
    # calculate new balanced line
    line_adj, _, mo_adj = simulateLoan(LOAN, ROI, 0, 'balanced', fixedPay=GOAL_BUDGET, stepPct=step)
    # update the line
    x_adj, y_adj = zip(*line_adj)
    line_adjusted.set_data(x_adj, y_adj)
    # Update label
    line_adjusted.set_label(f'Adjusted Step-Up ({step}%)')
    
    # calculate yearly payments
    years = math.ceil(mo_adj / 12)
    payments = []
    prev_pay = 0
    for year in range(1, years + 1):
        pay = GOAL_BUDGET * ((1 + step / 100) ** (year - 1))
        increase = pay - prev_pay if prev_pay > 0 else 0
        payments.append(f"Year {year}: ₹{int(pay):,} (+₹{int(increase):,})")
        prev_pay = pay
    
    # update text
    info_lines = [f'Adjusted Step-Up: {step}%'] + payments
    info_text.set_text('\n'.join(info_lines))
    
    # update legend
    ax.legend()
    fig.canvas.draw_idle()

slider.on_changed(update)

update(bestStep)

plt.show()
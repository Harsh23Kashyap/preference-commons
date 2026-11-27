"""Check the separate authored browser game against independent SciPy LP solutions."""
import json
import subprocess
from pathlib import Path
import numpy as np
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
CASES = [(preset, weight, rho, clone) for preset in ('cycle', 'opposed')
         for weight in (0, .3, .5, .8, 1) for rho in (0, .2, 1) for clone in (False, True)]
program = "import{makeGame}from'./website/game.mjs';console.log(JSON.stringify(" + json.dumps(CASES) + ".map(x=>makeGame(...x))));"
observed = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', program], cwd=ROOT))
maximum_error = 0
for case, result in zip(CASES, observed):
    matrices = np.asarray(result['matrices']); lower, upper = result['endpoints']; n = len(matrices[0])
    scenarios = [w * matrices[0] + (1-w) * matrices[1] for w in (lower, upper)]
    constraints = np.concatenate([np.column_stack([-m.T, np.ones(n)]) for m in scenarios])
    solved = linprog([0]*n+[-1], A_ub=constraints, b_ub=np.zeros(len(constraints)),
                     A_eq=[[1]*n+[0]], b_eq=[1], bounds=[(0,None)]*n+[(None,None)], method='highs-ds')
    assert solved.success, case
    p = np.asarray(result['probability']); value = result['value']
    error = abs(-solved.fun-value); maximum_error = max(maximum_error,error)
    assert error < 1e-7 and abs(p.sum()-1)<1e-7 and min(p)>=0, case
    assert min(float((p@m).min()) for m in scenarios) >= value-1e-7, case
    # Check every coordinate range over the optimal face, not an arbitrary clone split.
    full = np.concatenate([constraints, np.array([[0]*n+[-1]])])
    limits = np.concatenate([np.zeros(len(constraints)),[-value+1e-8]])
    for i, (lo,hi) in enumerate(result['ranges']):
        objective = np.zeros(n+1); objective[i]=1
        left = linprog(objective,A_ub=full,b_ub=limits,A_eq=[[1]*n+[0]],b_eq=[1],bounds=[(0,None)]*n+[(None,None)])
        right = linprog(-objective,A_ub=full,b_ub=limits,A_eq=[[1]*n+[0]],b_eq=[1],bounds=[(0,None)]*n+[(None,None)])
        assert abs(lo-left.fun)<1e-6 and abs(hi+right.fun)<1e-6, (case,i)
report = {'status':'passed','authored_games':len(CASES),'independent_solver':'SciPy HiGHS LP',
          'checks':['value','simplex','all opponent constraints','every optimal-face coordinate range'],
          'maximum_value_error':maximum_error,'human_results_used':False}
(ROOT/'results/browser-game-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))

// The authored game has at most four models. Enumerating its LP vertices avoids a solver dependency.
export function gaussian(matrix, vector) {
  const n = vector.length;
  const rows = matrix.map((row, index) => [...row, vector[index]]);
  for (let col = 0; col < n; col++) {
    let pivot = col;
    for (let r = col + 1; r < n; r++) if (Math.abs(rows[r][col]) > Math.abs(rows[pivot][col])) pivot = r;
    if (Math.abs(rows[pivot][col]) < 1e-10) return null;
    [rows[col], rows[pivot]] = [rows[pivot], rows[col]];
    const scale = rows[col][col];
    for (let c = col; c <= n; c++) rows[col][c] /= scale;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const factor = rows[r][col];
      for (let c = col; c <= n; c++) rows[r][c] -= factor * rows[col][c];
    }
  }
  return rows.map(row => row[n]);
}
export function solveGame(scenarios) {
  const n = scenarios[0].length;
  const constraints = [], rhs = [];
  for (const matrix of scenarios) for (let j = 0; j < n; j++) {
    constraints.push([...Array.from({length:n-1}, (_,i) => matrix[n-1][j] - matrix[i][j]), 1]);
    rhs.push(matrix[n-1][j]);
  }
  for (let i = 0; i < n-1; i++) {
    constraints.push(Array.from({length:n}, (_,j) => j === i ? -1 : 0)); rhs.push(0);
  }
  constraints.push([...Array(n-1).fill(1), 0]); rhs.push(1);
  let best = -Infinity, vertices = [];
  function visit(indices, start) {
    if (indices.length === n) {
      const x = gaussian(indices.map(i => constraints[i]), indices.map(i => rhs[i]));
      if (!x || constraints.some((row,i) => row.reduce((sum,v,j) => sum+v*x[j],0) > rhs[i]+1e-8)) return;
      const value = x[n-1], p = [...x.slice(0,n-1), 1-x.slice(0,n-1).reduce((a,b) => a+b,0)].map(v => Math.max(0,v));
      if (value > best+1e-8) { best=value; vertices=[p]; }
      else if (Math.abs(value-best) <= 1e-8) vertices.push(p);
      return;
    }
    for (let i = start; i <= constraints.length-(n-indices.length); i++) visit([...indices,i],i+1);
  }
  visit([],0);
  if (!vertices.length) throw new Error('No feasible game vertex found');
  // A fixed lexicographic representative is shown; the full optimal face is reported separately.
  vertices.sort((a,b) => { for(let i=0;i<n;i++) if(Math.abs(a[i]-b[i])>1e-8) return b[i]-a[i]; return 0; });
  return {probability:vertices[0],value:best,ranges:Array.from({length:n},(_,i) => [Math.min(...vertices.map(p=>p[i])),Math.max(...vertices.map(p=>p[i]))])};
}
export function makeGame(preset, weight, radius, clone) {
  const first = [[0,.6,.4],[-.6,0,.2],[-.4,-.2,0]];
  const cycle = [[0,.6,-.6],[-.6,0,.6],[.6,-.6,0]];
  const second = preset === 'cycle' ? cycle : [[0,-.4,-.6],[.4,0,-.2],[.6,.2,0]];
  const expand = matrix => clone ? matrix.map(row => [...row,row[0]]).concat([[...matrix[0],0]]) : matrix;
  const matrices = [expand(first),expand(second)];
  const endpoints = [Math.max(0,weight-radius),Math.min(1,weight+radius)];
  const scenarios = endpoints.map(w => matrices[0].map((row,i) => row.map((v,j) => w*v+(1-w)*matrices[1][i][j])));
  return {matrices,endpoints,...solveGame(scenarios)};
}

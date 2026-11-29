// Runs the exported LightGBM trees in the browser.
// row = array of numbers in FEATURES order; categorical features are category codes.
(function (root) {
  function scoreTree(nodes, row) {
    let i = 0;
    for (;;) {
      const n = nodes[i];
      if (typeof n === "number") return n;
      const v = row[n[0]];
      const goLeft = Array.isArray(n[1]) ? n[1].includes(v) : v <= n[1];
      i = goLeft ? n[2] : n[3];
    }
  }
  function scoreForest(trees, row) {
    let s = 0;
    for (const t of trees) s += scoreTree(t, row);
    return s;
  }
  const api = { scoreForest };
  if (typeof module !== "undefined") module.exports = api; else root.TreeModel = api;
})(this);

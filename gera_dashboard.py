"""Gera o dashboard interativo (docs/index.html) a partir do Base_Obras.db.  python gera_dashboard.py [caminho.db]"""
import json
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).parent
banco = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "Base_Obras.db"
con = sqlite3.connect(banco.resolve().as_uri() + "?mode=ro", uri=True)
q = lambda sql: con.execute(sql).fetchall()
dados = {
    "obras": q('select ID_Obra, Regional, Tipo_Obra, Empreiteira, Orcamento_CAPEX, Status, Fim_Real, Prazo_Regulatorio from Obras'),
    "av": q('select ID_Obra, substr(Mes_Referencia,1,7), "Fisico_Previsto_Acum_%", "Fisico_Real_Acum_%", Custo_Real_Acum from Avanco_Mensal order by 1, 2'),
    "eq": q('select Regional, Equipes_Disponiveis, Produtividade_obras_por_equipe_mes, Ligacoes_em_Backlog from Equipes join Backlog_Ligacoes using(Regional)'),
}

HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Carteira de Obras · Dashboard</title>
<style>
:root{--page:#f4f3ef;--card:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--line:#e4e3df;--blue:#2a78d6;--orange:#eb6834;--crit:#d03b3b;--muted:#b9b8b3}
@media (prefers-color-scheme:dark){:root{--page:#111110;--card:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--line:#33332f;--blue:#3987e5;--orange:#d95926;--crit:#e25555;--muted:#55544f}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.45 system-ui,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:24px;margin:0}h2{font-size:16px;margin:0 0 12px}
p.sub,.nota{color:var(--ink2);margin:4px 0}.nota{font-size:13px;margin-top:10px}
a{color:var(--blue)}
.filtros{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
label{display:flex;flex-direction:column;font-size:12px;color:var(--ink2);gap:4px}
select,button{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 10px}
button{cursor:pointer;align-self:flex-end}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;min-width:0}
.kpis .card span{font-size:12px;color:var(--ink2)}.kpis .card b{display:block;font-size:22px}
.grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:12px;margin-top:12px}
.larga{margin-top:12px}
svg{width:100%;height:auto;display:block}svg text{fill:var(--ink2);font-size:12px}
.legenda{display:flex;flex-wrap:wrap;gap:16px;font-size:12px;color:var(--ink2);margin-bottom:8px}
.legenda i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;background:var(--blue)}
.legenda i.o{background:var(--orange)}.legenda i.c{background:var(--crit)}.legenda i.m{background:var(--muted)}
.lin{display:grid;grid-template-columns:130px 1fr 118px;gap:8px;align-items:center;margin:8px 0;font-size:13px}
.trilho{height:18px;position:relative;display:block}
.barra{display:block;height:100%;background:var(--blue);border-radius:0 4px 4px 0;min-width:2px}
.barra.c{background:var(--crit)}.barra.o{background:var(--orange)}
.meta{position:absolute;top:-4px;bottom:-4px;border-left:1px dashed var(--ink2)}
.duas .trilho{height:auto}.duas .barra{height:10px;margin:2px 0}
.tabela{overflow:auto;max-height:420px}table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{color:var(--ink2);font-weight:600;position:sticky;top:0;background:var(--card);cursor:pointer}
th:nth-child(-n+4),td:nth-child(-n+4){text-align:left}td.ruim{color:var(--crit);font-weight:700}
.sim{display:grid;grid-template-columns:190px 1fr 96px;gap:10px;align-items:center;margin:6px 0;font-size:13px}
input[type=range]{width:100%;accent-color:var(--blue)}
#dica{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);padding:6px 9px;border-radius:6px;font-size:12px;display:none;z-index:9;white-space:pre-line}
@media (max-width:560px){.lin{grid-template-columns:96px 1fr 96px}.sim{grid-template-columns:1fr 1fr 70px}}
</style>
</head>
<body>
<main>
<h1>Controle da Carteira de Obras de Rede Elétrica</h1>
<p class="sub">Base fictícia criada para estudo. Data de corte: 31/10/2026.
<a href="https://github.com/brennerbritoo/controle-carteira-obras-rede-eletrica">Código</a> ·
<a href="https://medium.com/@brenner.britoo/controle-da-carteira-de-obras-de-rede-el%C3%A9trica-caminho-cr%C3%ADtico-valor-agregado-e-dimensionamento-e1883ab42c0a">Artigo</a></p>
<div class="filtros">
  <label>Regional<select id="fReg"></select></label>
  <label>Empreiteira<select id="fEmp"></select></label>
  <label>Tipo de obra<select id="fTipo"></select></label>
  <button id="limpar">Limpar filtros</button>
</div>
<div class="kpis" id="kpis"></div>
<section class="card larga"><h2>Curva S: avanço físico acumulado (ponderado pelo CAPEX)</h2>
  <div class="legenda"><span><i></i>Previsto</span><span><i class="o"></i>Real</span></div><div id="curva"></div></section>
<div class="grade">
  <section class="card"><h2>SPI (prazo) por regional</h2><div id="spiReg"></div><p class="nota">Linha tracejada: meta 0,90. Em vermelho: abaixo da meta. Só obras em execução.</p></section>
  <section class="card"><h2>SPI (prazo) por empreiteira</h2><div id="spiEmp"></div><p class="nota">SPI = valor agregado ÷ valor planejado.</p></section>
</div>
<section class="card larga"><h2>Obras em execução</h2><div class="tabela"><table id="tab"></table></div>
  <p class="nota">Clique no título de uma coluna para ordenar.</p></section>
<section class="card larga"><h2>Equipes para zerar o backlog de ligações</h2>
  <div class="sim"><label for="prazo">Prazo para zerar</label><input type="range" id="prazo" min="1" max="6" value="3"><span id="prazoTxt"></span></div>
  <div class="legenda"><span><i></i>Disponíveis</span><span><i class="o"></i>Necessárias</span></div><div id="equipes"></div>
  <p class="nota">Só o filtro de regional se aplica aqui.</p></section>
<section class="card larga"><h2>Caminho crítico da nova subestação: simule atrasos</h2>
  <div class="legenda"><span><i class="c"></i>Crítica (folga 0)</span><span><i></i>Com folga</span><span><i class="m"></i>Folga</span></div>
  <div id="gantt"></div><p id="cpmRes"></p><div id="atrasos"></div>
  <p class="nota">Mova uma barra para somar dias de atraso à atividade. Os filtros não se aplicam aqui.</p></section>
<section class="card larga"><h2>Valor agregado: simulador de custo final de uma obra</h2>
  <div id="evm"></div><p id="evmRes"></p>
  <p class="nota">Exemplo com orçamento de R$ 2.000.000. Otimista: o desvio de custo não se repete. Tendência: o ritmo de custo atual (CPI) continua.</p></section>
</main>
<div id="dica"></div>
<script>
const D = __DADOS__;
const $ = id => document.getElementById(id);
const NOMES = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"];
const num = (v, c = 0) => v.toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c});
const nd = (v, c = 2) => isFinite(v) ? num(v, c) : "–";
const mi = v => "R$ " + num(v / 1e6, 1) + " mi";
const soma = a => a.reduce((x, y) => x + y, 0);
const obras = D.obras.map(([id, reg, tipo, emp, capex, status, fim, prazo]) => ({id, reg, tipo, emp, capex, status, fim, prazo, av: []}));
const porId = Object.fromEntries(obras.map(o => [o.id, o]));
D.av.forEach(([id, mes, fp, fr, ac]) => porId[id].av.push({mes, fp, fr, ac}));
obras.forEach(o => { const u = o.av[o.av.length - 1];
  Object.assign(o, {fp: u.fp, fr: u.fr, ac: u.ac, pv: o.capex * u.fp / 100, ev: o.capex * u.fr / 100});
  o.spi = o.ev / o.pv; o.cpi = o.ev / o.ac; });
const meses = [...new Set(D.av.map(r => r[1]))].sort();
const spiDe = l => soma(l.map(o => o.ev)) / soma(l.map(o => o.pv));

function barrasSpi(alvo, lista, campo) {
  const g = [...new Set(lista.map(o => o[campo]))].map(n => { const l = lista.filter(o => o[campo] === n); return {n, l, v: spiDe(l)}; }).sort((a, b) => a.v - b.v);
  const max = Math.max(1.1, ...g.map(x => x.v));
  $(alvo).innerHTML = g.map(x => `<div class="lin" data-dica="${x.n}\nSPI: ${nd(x.v)}\n${x.l.length} obras em execução"><span>${x.n}</span>
    <span class="trilho"><span class="barra ${x.v < .9 ? "c" : ""}" style="width:${x.v / max * 100}%"></span><span class="meta" style="left:${.9 / max * 100}%"></span></span>
    <span>${nd(x.v)}${x.v < .9 ? " ▼" : ""} (${x.l.length})</span></div>`).join("") || "<p class='nota'>Sem obras em execução neste filtro.</p>";
}

function curvaS(lista) {
  if (!lista.length) { $("curva").innerHTML = "<p class='nota'>Nenhuma obra neste filtro.</p>"; return; }
  const total = soma(lista.map(o => o.capex));
  const pts = meses.map(m => { let p = 0, r = 0; lista.forEach(o => { const h = o.av.filter(a => a.mes <= m).pop();
    if (h) { p += h.fp * o.capex; r += h.fr * o.capex; } }); return {m, p: p / total, r: r / total}; });
  const W = 1000, H = 280, x = i => 44 + i * (W - 110) / (meses.length - 1), y = v => 250 - v * 2.3;
  const linha = (k, cor) => `<polyline fill="none" stroke="var(--${cor})" stroke-width="2.5" points="${pts.map((p, i) => x(i) + "," + y(p[k])).join(" ")}"/>` +
    pts.map((p, i) => `<circle cx="${x(i)}" cy="${y(p[k])}" r="4.5" fill="var(--${cor})"/>`).join("");
  const u = pts[pts.length - 1];
  $("curva").innerHTML = `<svg viewBox="0 0 ${W} ${H}">` +
    [0, 25, 50, 75, 100].map(v => `<line x1="44" x2="${W - 66}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="4" y="${y(v) + 4}">${v}%</text>`).join("") +
    linha("p", "blue") + linha("r", "orange") +
    `<text x="${W - 58}" y="${y(u.p) - 2}">${num(u.p, 1)}%</text><text x="${W - 58}" y="${y(u.r) + 12}">${num(u.r, 1)}%</text>` +
    pts.map((p, i) => `<text x="${x(i)}" y="272" text-anchor="middle">${NOMES[+p.m.slice(5) - 1]}</text>
      <rect x="${x(i) - 30}" y="10" width="60" height="245" fill="transparent" data-dica="${NOMES[+p.m.slice(5) - 1]}/26\nPrevisto: ${num(p.p, 1)}%\nReal: ${num(p.r, 1)}%\nDiferença: ${num(p.p - p.r, 1)} p.p."/>`).join("") + "</svg>";
}

let ordem = {k: "spi", d: 1};
const COLS = [["id","Obra"],["reg","Regional"],["tipo","Tipo"],["emp","Empreiteira"],["capex","CAPEX"],["fp","% previsto"],["fr","% real"],["spi","SPI"],["cpi","CPI"]];
function tabela(ex) {
  const l = [...ex].sort((a, b) => { const x = a[ordem.k], y = b[ordem.k];
    return ordem.d * (typeof x === "string" ? x.localeCompare(y) : (isFinite(x) ? x : 1e9) - (isFinite(y) ? y : 1e9)); });
  $("tab").innerHTML = "<tr>" + COLS.map(([k, n]) => `<th data-k="${k}">${n}${ordem.k === k ? (ordem.d > 0 ? " ▲" : " ▼") : ""}</th>`).join("") + "</tr>" +
    l.map(o => `<tr><td>${o.id}</td><td>${o.reg}</td><td>${o.tipo}</td><td>${o.emp}</td><td>R$ ${num(o.capex)}</td><td>${num(o.fp, 1)}</td><td>${num(o.fr, 1)}</td>
    <td class="${o.spi < .9 ? "ruim" : ""}">${nd(o.spi)}</td><td>${nd(o.cpi)}</td></tr>`).join("");
  document.querySelectorAll("th[data-k]").forEach(th => th.onclick = () => {
    ordem = {k: th.dataset.k, d: ordem.k === th.dataset.k ? -ordem.d : 1}; tabela(ex); });
}

function equipes() {
  const m = +$("prazo").value, reg = $("fReg").value;
  $("prazoTxt").textContent = m + (m > 1 ? " meses" : " mês");
  const l = D.eq.filter(e => !reg || e[0] === reg).map(([r, disp, prod, back]) => ({r, disp, back, nec: Math.ceil(back / (prod * m) - 1e-9)}))
    .sort((a, b) => (a.disp - a.nec) - (b.disp - b.nec));
  const max = Math.max(...D.eq.map(e => Math.max(e[1], Math.ceil(e[3] / (e[2] * m)))));
  $("equipes").innerHTML = l.map(e => { const s = e.disp - e.nec;
    return `<div class="lin duas" data-dica="${e.r}\nBacklog: ${e.back} ligações\nDisponíveis: ${e.disp}\nNecessárias: ${e.nec}"><span>${e.r}</span>
    <span class="trilho"><span class="barra" style="width:${e.disp / max * 100}%"></span><span class="barra o" style="width:${e.nec / max * 100}%"></span></span>
    <span>${s < 0 ? "▼ faltam " + -s : s > 0 ? "sobram " + s : "equilibrado"}</span></div>`; }).join("");
}

const ATIV = [["A","Projeto executivo",10,[]],["B","Licenciamento ambiental",20,["A"]],["C","Compra do transformador",45,["A"]],
  ["D","Terraplenagem",15,["B"]],["E","Obras civis",25,["D"]],["F","Montagem eletromecânica",20,["C","E"]],
  ["G","Linha de conexão",30,["B"]],["H","Comissionamento e testes",7,["F","G"]],["I","Energização",2,["H"]]];
function cpm() {
  const t = {};
  ATIV.forEach(([k, n, d, pre], i) => { const dur = d + +$("a" + i).value, es = Math.max(0, ...pre.map(p => t[p].ef));
    $("at" + i).textContent = "+" + $("a" + i).value + " dias"; t[k] = {k, n, dur, es, ef: es + dur, pre}; });
  const fim = Math.max(...Object.values(t).map(a => a.ef));
  [...ATIV].reverse().forEach(([k]) => { const suc = ATIV.filter(a => a[3].includes(k)).map(a => t[a[0]].ls);
    t[k].lf = suc.length ? Math.min(...suc) : fim; t[k].ls = t[k].lf - t[k].dur; t[k].folga = t[k].lf - t[k].ef; });
  const W = 1000, x = v => 210 + v * (W - 225) / Math.max(fim, 99);
  $("gantt").innerHTML = `<svg viewBox="0 0 ${W} ${ATIV.length * 30 + 6}">` + Object.values(t).map((a, i) => {
    const y = i * 30 + 6, dica = `data-dica="${a.k} · ${a.n}\nDuração: ${a.dur} dias\nDo dia ${a.es} ao ${a.ef}\nFolga: ${a.folga} dias"`;
    return `<text x="0" y="${y + 14}">${a.k}  ${a.n}</text>` +
      (a.folga ? `<rect x="${x(a.ef)}" y="${y}" width="${x(a.lf) - x(a.ef)}" height="19" fill="var(--muted)" opacity=".6" ${dica}/>` : "") +
      `<rect x="${x(a.es)}" y="${y}" width="${x(a.ef) - x(a.es) - 2}" height="19" rx="4" fill="var(--${a.folga ? "blue" : "crit"})" ${dica}/>`; }).join("") + "</svg>";
  $("cpmRes").innerHTML = `Prazo do projeto: <b>${fim} dias</b>${fim > 99 ? ` (+${fim - 99} sobre os 99 originais)` : ""}. Caminho crítico: <b>${Object.values(t).filter(a => !a.folga).map(a => a.k).join(" → ")}</b>.`;
}

const EVM = [["plan","% físico planejado",1,100,60],["real","% físico realizado",1,100,45],["ac","Custo real (R$ mil)",100,2500,1100]];
function evm() {
  const BAC = 2e6, p = +$("plan").value / 100, r = +$("real").value / 100, ac = +$("ac").value * 1000;
  $("plant").textContent = num(p * 100) + "%"; $("realt").textContent = num(r * 100) + "%"; $("act").textContent = "R$ " + num(ac / 1000) + " mil";
  const ev = BAC * r, spi = r / p, cpi = ev / ac;
  $("evmRes").innerHTML = `SPI (prazo): <b>${nd(spi)}</b> · CPI (custo): <b>${nd(cpi)}</b><br>Custo final estimado: <b>R$ ${num(ac + BAC - ev)}</b> (otimista) ou <b>R$ ${num(BAC / cpi)}</b> (tendência).`;
}

function desenha() {
  const f = {reg: $("fReg").value, emp: $("fEmp").value, tipo: $("fTipo").value};
  const l = obras.filter(o => Object.entries(f).every(([k, v]) => !v || o[k] === v));
  const ex = l.filter(o => o.status === "Em execução"), co = l.filter(o => o.status === "Concluída");
  $("kpis").innerHTML = [["Obras", `${l.length}`], ["CAPEX orçado", mi(soma(l.map(o => o.capex)))], ["Custo realizado", mi(soma(l.map(o => o.ac)))],
    ["SPI (prazo)", nd(spiDe(ex))], ["CPI (custo)", nd(soma(ex.map(o => o.ev)) / soma(ex.map(o => o.ac)))],
    ["Atrasadas (SPI < 0,9)", `${ex.filter(o => o.spi < .9).length} de ${ex.length}`],
    ["No prazo regulatório", `${co.filter(o => o.fim <= o.prazo).length} de ${co.length}`]]
    .map(([a, b]) => `<div class="card"><span>${a}</span><b>${b}</b></div>`).join("");
  curvaS(l); barrasSpi("spiReg", ex, "reg"); barrasSpi("spiEmp", ex, "emp"); tabela(ex); equipes();
}

for (const [id, k, todos] of [["fReg","reg","Todas"],["fEmp","emp","Todas"],["fTipo","tipo","Todos"]]) {
  $(id).innerHTML = `<option value="">${todos}</option>` + [...new Set(obras.map(o => o[k]))].sort().map(v => `<option>${v}</option>`).join("");
  $(id).onchange = desenha;
}
$("atrasos").innerHTML = ATIV.map(([k, n], i) => `<div class="sim"><label for="a${i}">${k} · ${n}</label><input type="range" id="a${i}" min="0" max="40" value="0"><span id="at${i}"></span></div>`).join("");
ATIV.forEach((_, i) => $("a" + i).oninput = cpm);
$("evm").innerHTML = EVM.map(([id, n, a, b, v]) => `<div class="sim"><label for="${id}">${n}</label><input type="range" id="${id}" min="${a}" max="${b}" value="${v}"><span id="${id}t"></span></div>`).join("");
EVM.forEach(([id]) => $(id).oninput = evm);
$("prazo").oninput = equipes;
$("limpar").onclick = () => { ["fReg","fEmp","fTipo"].forEach(i => $(i).value = ""); $("prazo").value = 3;
  ATIV.forEach((_, i) => $("a" + i).value = 0); EVM.forEach(([id,,,, v]) => $(id).value = v); desenha(); cpm(); evm(); };
document.addEventListener("pointermove", e => {
  const el = e.target.closest("[data-dica]"), d = $("dica");
  d.style.display = el ? "block" : "none";
  if (el) { d.textContent = el.dataset.dica;
    d.style.left = Math.min(e.clientX + 12, innerWidth - d.offsetWidth - 8) + "px"; d.style.top = e.clientY + 14 + "px"; }
});
desenha(); cpm(); evm();
</script>
</body>
</html>
"""

saida = AQUI / "docs" / "index.html"
saida.parent.mkdir(exist_ok=True)
saida.write_text(HTML.replace("__DADOS__", json.dumps(dados, ensure_ascii=False)), encoding="utf-8")
print(f"gerado: {saida} ({len(dados['obras'])} obras)")

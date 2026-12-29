const $ = (id) => document.getElementById(id),
  set = (id, s) => ($(id).textContent = s);
let context = null;
let db,
  scan,
  foods,
  busy = false,
  group = "All",
  historyList = [],
  revision = 0;
const table = (heads, rows) =>
  "<table><thead><tr>" +
  heads.map((h) => "<th>" + h + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map((r) => "<tr>" + r.map((v) => "<td>" + v + "</td>").join("") + "</tr>")
    .join("") +
  "</tbody></table>";
const num = (n) => Number(n.toFixed(2)),
  pct = (n, total) => ((100 * n) / total).toFixed(2) + "%";
function view(lab) {
  $("print").disabled = !lab && !scan;
  $("studio").hidden = lab;
  $("experiments").hidden = !lab;
  $("analyze").classList.toggle("active", !lab);
  $("lab").classList.toggle("active", lab);
  scrollTo(0, 0);
}
$("analyze").onclick = () => view(false);
$("lab").onclick = () => view(true);
const references = {"Cantaloupe": "Cantaloupe.jpg", "Mango": "Mango.jpg", "Coconut": "Coconut.jpg", "Kiwi": "Kiwi.jpg", "Banana": "Banana.jpg", "Pear": "Pear.jpg", "Watermelon": "Watermelon.jpg", "Lychee": "Lychee.jpg", "Tomato": "Tomato.jpg", "Carrot": "Carrot.png", "Cucumber": "Cucumber.jpg", "Lemon": "Lemon.png", "Pineapple": "Pineapple.jpg", "Cherry": "Cherry.jpg", "Pomegranate": "Pomegranate.jpg", "Apple": "Apple.png", "Grapes": "Grapes.jpg", "Grapefruit": "Grapefruit.jpg", "Orange": "Orange.png", "Strawberry": "Strawberry.jpg"};
const photoRoot = new URL("photos/", document.currentScript.src);
const heading = $("frame").previousElementSibling;
const backToScan = document.createElement("button");
backToScan.type = "button";
backToScan.hidden = true;
backToScan.style.cssText = "width:100%;margin-bottom:10px";
$("caption").after(backToScan);
backToScan.onclick = () => {
  if (!scan || busy) return;
  $("food").value = scan.scores[0][0];
  profile();
};
function showReference(name) {
  const manual = Boolean(name);
  const wasManual = !backToScan.hidden;
  backToScan.hidden = !manual;
  $("scores").hidden = manual;
  $("normal").parentElement.hidden = manual;
  heading.querySelector("h2").textContent = manual ? "Selected food" : "Image analysis";
  heading.querySelector("small").textContent = manual ? "Reference photo" : "CLIP + CNN";
  $("photo").alt = manual ? name + " reference photo" : "Model input crop";
  if (manual) {
    set("flag",name);
    set("alert","");
    set("caption","Example photo for your selection. No model prediction.");
    backToScan.textContent = "↩  Back to scan · " + scan.scores[0][0];
    const url = new URL(references[name],photoRoot).href;
    if ($("photo").src !== url) $("photo").src = url;
  } else {
    set("flag","224 × 224");
    if (wasManual && scan) imageMode(false);
  }
}
function imageMode(heat) {
  if (!scan) return;
  $("photo").src = heat ? scan.heat : scan.crop;
  $("heat").classList.toggle("active", heat);
  $("normal").classList.toggle("active", !heat);
  set(
    "caption",
    heat
      ? "Red = greater support for the top class. This is a coarse map, not an object boundary."
      : "Center crop used by the classifier.",
  );
}
$("normal").onclick = () => imageMode(false);
$("heat").onclick = () => imageMode(true);
async function run(sample, file) {
  if (busy) return;
  busy = true;
  visible(
    false,
    "Checking the image. First use downloads the CLIP vision encoder.",
  );
  revision++;
  set("alert", "Running MobileNetV2…");
  $("send").disabled = true;
  try {
    const data = new FormData();
    if (file) data.append("image", file);
    const r = await nvRequest("/api/scan?sample=" + sample, {
      method: "POST",
      body: data,
    });
    if (r.status === 413) throw Error("Use an image below 10 MB.");
    const v = await r.json();
    if (v.error) throw Error(v.error);
    if (v.decision === "review") {
      const [food,score] = v.scores[0];
      set("alert","");
      set("state","Confirm food");
      set("caption","Check the image before confirming.");
      const alternative = v.screening_label && v.screening_label !== food;
      set("rejection", (alternative ? "CLIP suggests " + v.screening_label + ". The CNN suggests " : "Both models suggest ") + food + " (" + pct(score,1) + "). Only confirm if the photo shows " + food + ". Otherwise upload another photo.");
      $("placeholder").hidden = true;
      $("photo").src = v.crop;
      $("photo").hidden = false;
      set("confirm","Confirm " + food);
      $("confirm").hidden = false;
      $("confirm").onclick = () => acceptScan(v);
    } else acceptScan(v);
  } catch (e) {
    busy = false;
    visible(false, e.message);
    set("alert", e.message);
  } finally {
    busy = false;
    $("send").disabled = !scan;
  }
}
function acceptScan(v) {
    $("send").disabled = false;
    scan = v;
    visible(true);
    $("grams").value = v.scores[0][0] === "Apple" ? 182 : 100;
    $("count").value = 1;
    $("portions").value = 1;

    imageMode(false);
    $("scores").innerHTML = v.scores
      .map(
        ([n, s]) =>
          '<div class="score"><div class="line">' +
          n +
          "<span>" +
          pct(s, 1) +
          '</span></div><div class="track"><div style="width:' +
          100 * s +
          '%"></div></div></div>',
      )
      .join("");
    $("food").value = v.scores[0][0];
    set("alert", v.scores[0][1] < 0.65 ? "Low score. Verify the food." : "");
    historyList = [];
    resetChat();
    profile();
    if (v.decision === "review") set("state","Confirmed by user");
}
$("upload").onclick = () => $("file").click();
$("file").onchange = (e) => {
  const f = e.target.files[0];
  if (f) run("", f);
  e.target.value = "";
};
for (const n of ["apple", "banana"]) $(n).onclick = () => run(n);
function profile() {
  resetChat();
  revision++;
  set("answer", "");
  const name = $("food").value,
    g = +$("grams").value;
  showReference(name === scan.scores[0][0] ? null : name);
  if (!Number.isInteger(g) || g < 1 || g > 1000) {
    set("profile", "Enter a whole number from 1 to 1000.");
    set("table", "");
    $("extras").hidden = true;
    $("print").disabled = true;
    $("assistant").hidden = true;
    set("serving", "");
    return;
  }
  if (name === $("other").value)
    $("other").value = name === "Orange" ? "Apple" : "Orange";
  $("extras").hidden = false;
  $("assistant").hidden = false;
  $("print").disabled = false;
  $("medium").hidden = name !== "Apple";
  set(
    "serving",
    name === "Apple" && g === 182
      ? "1 medium apple · with skin"
      : g + " g · " + name.toLowerCase(),
  );
  set(
    "state",
    name === scan.scores[0][0] ? (scan.decision === "review" ? "Confirmed by user" : "✓　Screening passed") : "Manual selection",
  );
  planner(name, g);
  const second = $("other").value;
  const row = (n) => db.foods[n].slice(2).map((x) => num((x * g) / 100)),
    a = row(name),
    b = row(second);
  $("source").href =
    "https://fdc.nal.usda.gov/food-details/" + db.foods[name][1] + "/nutrients";
  $("source").title = db.foods[name][0];
  $("profile").innerHTML =
    '<div class="cards">' +
    db.fields
      .slice(0, 4)
      .map(
        (field, i) =>
          '<div class="tile">' +
          field.split(" (")[0] +
          "<b>" +
          a[i] +
          " <span>" +
          field.match(/\((.*)\)/)[1] +
          "</span></b><span>" +
          second +
          " · " +
          b[i] +
          "</span></div>",
      )
      .join("") +
    "</div>";
  $("table").innerHTML =
    table(
      ["Nutrient", name, second, "Difference"],
      db.fields.map((k, i) => [k, a[i], b[i], num(a[i] - b[i])]),
    ) +
    '<a target="_blank" href="https://fdc.nal.usda.gov/food-details/' +
    db.foods[second][1] +
    '/nutrients">' +
    db.foods[second][0] +
    " ↗</a>";
}
for (const id of ["grams", "food", "other"]) $(id).oninput = profile;
function choose(q) {
  $("query").value = q;
  $("library").close();
  $("query").focus();
  set("answer", "");
  revision++;
}
function list() {
  $("items").replaceChildren();
  for (const [k, questions] of Object.entries(db.bank)) {
    if (group !== "All" && k !== group) continue;
    for (const q of questions.filter((q) =>
      q.toLowerCase().includes($("search").value.toLowerCase()),
    )) {
      const b = document.createElement("button");
      b.textContent = q;
      b.onclick = () => choose(q);
      $("items").append(b);
    }
  }
  if (!$("items").children.length)
    set("items", "No matches. Try another word or category.");
  $("items").scrollTop = 0;
}
$("browse").onclick = () => {
  $("search").value = "";
  $("groups").firstChild.click();
  $("library").showModal();
};
$("close").onclick = () => $("library").close();
$("search").oninput = list;
for (const b of document.querySelectorAll("#shortcuts button:not(#browse)"))
  b.onclick = () => choose(b.textContent);
$("query").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("send").click();
  }
};
$("query").oninput = () => {
  revision++;
  set("answer", "");
};
$("send").onclick = async () => {
  if (!scan || !$("grams").reportValidity() || !+$("grams").value) return;
  const payload = {
    food: $("food").value,
    other: $("other").value,
    grams: +$("grams").value,
    q: $("query").value,
    context,
  };
  const rev = revision;
  $("send").disabled = true;
  set(
    "answer",
    "Qwen is interpreting your question… First use downloads 380 MiB.",
  );
  try {
    const r = await nvRequest("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const v = await r.json();
    if (rev !== revision) return;
    if (v.error) throw Error(v.error);
    context = v.context;
    historyList.push({ q: payload.q, ...v });
    historyList = historyList.slice(-6);
    set("answer", "");
    $("query").value = "";
    $("query").placeholder = "Ask a follow-up…";
    renderThread();
    $("query").scrollIntoView({ block: "nearest" });
  } catch (e) {
    if (rev === revision) set("answer", e.message);
  } finally {
    $("send").disabled = false;
  }
};
function matrix() {
  const m = db.metrics[$("model").value].confusion;
  $("matrix").innerHTML = table(
    ["Actual", ...foods.map((x) => x.slice(0, 3))],
    m.map((r, i) => [
      foods[i],
      ...r.map(
        (v, j) =>
          '<button data-row="' +
          i +
          '" data-col="' +
          j +
          '" style="background:' +
          (v ? (i === j ? "#b4e6c6" : "#ffcead") : "#f3f5ef") +
          '">' +
          v +
          "</button>",
      ),
    ]),
  );
  $("matrix")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          const { row: i, col: j } = b.dataset;
          set(
            "cell",
            foods[i] +
              " → " +
              foods[j] +
              ": " +
              m[i][j] +
              " of " +
              m[i].reduce((a, b) => a + b) +
              " images.",
          );
        }),
    );
  set("cell", "Choose a cell to inspect a prediction count.");
}
function experiments() {
  const pairs = Object.entries(db.metrics);
  const modelStats = db.metrics.MobileNetV2;
  set("split",modelStats.train + " training images · " + modelStats.test + " held out · " + modelStats.loss.length + " epochs");
  $("metrics").innerHTML = table(
    ["Pipeline", "Accuracy", "Macro F1", "Loss"],
    pairs.map(([k, m]) => [
      k,
      pct(m.report.accuracy, 1),
      m.report["macro avg"]["f1-score"].toFixed(3),
      m.test_loss.toFixed(3),
    ]),
  );
  $("curve").innerHTML =
    '<svg viewBox="0 0 460 150"><path stroke="#d8e6db" d="M30 12H452M30 70H452M30 128H452"/><g fill="#50665e" font-size="11"><text x="0" y="16">4.0</text><text x="0" y="74">2.0</text><text x="4" y="130">0</text><text x="27" y="145">1</text><text x="206" y="145">Epoch</text><text x="435" y="145">20</text></g>' +
    pairs
      .map(
        ([k, m], j) =>
          '<polyline stroke="' +
          (j ? "#5c72d0" : "#19875b") +
          '" stroke-width="3" fill="none" points="' +
          m.loss
            .map((v, i) => 30 + i * 22 + "," + (128 - (v * 116) / 4.0))
            .join(" ") +
          '"/>',
      )
      .join("") +
    "</svg>";
  $("model").onchange = matrix;
  matrix();
  $("stress").innerHTML = table(
    ["Condition", "Correct", "Accuracy", "Confident errors"],
    Object.entries(db.stress).map(([k, v]) => [
      k,
      v.correct,
      pct(v.correct, v.n),
      v.confident_errors,
    ]),
  );
  $("qa").innerHTML = table(
    ["Prompt set", "Raw Qwen", "Checked plan"],
    ["Templates", "Extra", "Total"].map((k, i) => {
      let r = db.qa.filter((x) => i === 2 || (x.group === "Extra") === !!i);
      return [
        k,
        ...["raw", "final"].map(
          (f) => r.filter((x) => x.expected === x[f]).length + " / " + r.length,
        ),
      ];
    }),
  );
  const mark = (a, b) => (a === b ? a : '<span class="miss">' + a + "</span>");
  $("audit").innerHTML = table(
    ["Question", "Expected", "Raw Qwen", "Checked"],
    db.qa.map((x) => [
      x.prompt,
      x.expected,
      mark(x.raw, x.expected),
      mark(x.final, x.expected),
    ]),
  );
  $("export").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(db, null, 2)], { type: "application/json" }),
    );
    a.download = "experiment-results.json";
    a.click();
    URL.revokeObjectURL(a.href);
  };
}
async function init() {
  db = await (await nvRequest("/api/info")).json();
  foods = Object.keys(db.foods);
  for (const id of ["food", "other"])
    for (const n of foods) $(id).add(new Option(n, n));
  $("other").value = "Orange";
  set("limits", foods.join(", ") + ".");
  for (const k of ["All", ...Object.keys(db.bank)]) {
    const b = document.createElement("button");
    b.textContent = k;
    b.onclick = () => {
      group = k;
      [...$("groups").children].forEach((t) =>
        t.classList.toggle("active", t === b),
      );
      list();
    };
    $("groups").append(b);
  }
  set("supported", foods.join(" · "));
  $("screenTable").innerHTML = table(
    ["Group", "Tested", "Auto-accepted", "Withheld", "Of which review"],
    Object.entries(db.guard).map(([k, v]) => [
      k,
      v.total,
      v.accepted,
      v.rejected,
      v.review,
    ]),
  );
  experiments();
  run("apple");
}
init().catch(() =>
  set("alert", "Could not load the experiment records. Restart the server."),
);
function visible(ok, message) {
  $("confirm").hidden = true;
  $("confirm").onclick = null;
  $("empty").hidden = ok;
  $("results").hidden = !ok;
  $("extras").hidden = !ok;
  for (const id of ["jumpDaily", "jumpMeals", "jumpAsk"]) $(id).disabled = !ok;
  $("placeholder").hidden = ok;
  $("flag").hidden = !ok;
  for (const id of ["normal", "heat"]) $(id).disabled = !ok;
  if (!ok) {
    scan = null;
    showReference(null);
    $("photo").removeAttribute("src");
    $("photo").hidden = true;
    set("scores", "");
    resetChat();
    set("answer", "");
    set("rejection", message);
    set("caption", "No active prediction.");
    set("state", busy ? "Checking image…" : "Review required");
    $("print").disabled = true;
  } else {
    $("photo").hidden = false;
    $("print").disabled = false;
    set("state", "✓　Screening passed");
  }
}
function planner(name, g) {
  const count = +$("count").value,
    total = g * count;
  const amounts = db.foods[name].slice(2).map((x) => (x * total) / 100);
  const title =
    name === "Apple" && g === 182
      ? count + " medium apple" + (count === 1 ? "" : "s")
      : count + " × " + g + " g of " + name.toLowerCase();
  $("total").innerHTML =
    "<label>DAILY SCENARIO</label><h3>" +
    title +
    "</h3><div>" +
    total +
    " g　·　" +
    num(amounts[0]) +
    " kcal</div><hr>Over seven days<br><b>" +
    num(7 * amounts[1]) +
    " g fiber</b> from this food";
  const facts = [
    [
      1,
      28,
      "Fiber",
      "g",
      "Fiber with adequate fluids helps keep stools soft.",
      "https://www.niddk.nih.gov/health-information/digestive-diseases/constipation/eating-diet-nutrition",
    ],
    [
      2,
      90,
      "Vitamin C",
      "mg",
      "The body needs vitamin C to make collagen.",
      "https://ods.od.nih.gov/factsheets/VitaminC-HealthProfessional/",
    ],
    [
      3,
      15,
      "Vitamin E",
      "mg",
      "Vitamin E helps protect cells from oxidative damage.",
      "https://ods.od.nih.gov/factsheets/VitaminE-Consumer/",
    ],
    [
      8,
      4700,
      "Potassium",
      "mg",
      "Potassium supports nerve signaling and muscle function.",
      "https://ods.od.nih.gov/factsheets/Potassium-Consumer/",
    ],
  ];
  $("dv").innerHTML = facts
    .map(([i, ref, n, u, desc, url]) => {
      const ratio = (amounts[i] / ref) * 100;
      return (
        '<div><div class="line"><strong>' +
        n +
        "</strong><span>" +
        num(amounts[i]) +
        " " +
        u +
        "　·　" +
        ratio.toFixed(1) +
        '% DV</span></div><div class="track"><div style="width:' +
        Math.min(100, ratio) +
        '%"></div></div><a target="_blank" rel="noopener" href="' +
        url +
        '">' +
        desc +
        " ↗</a></div>"
      );
    })
    .join("");
  set("ideas", name + " salad ideas");
  const servings = +$("portions").value;
  $("menu").innerHTML = db.recipes[name]
    .map(
      (r, i) =>
        "<section><label>0" +
        (i + 1) +
        "　/　NO COOK</label><h3>" +
        r.title +
        "</h3><p>" +
        r.values[0] +
        " kcal　·　" +
        r.values[1] +
        " g fiber　·　" +
        r.values[2] +
        " mg vitamin C</p>" +
        Object.entries(r.items)
          .map(
            ([k, v]) =>
              '<div class="line ing"><span>' +
              k +
              "</span><b>" +
              v * servings +
              " g</b></div>",
          )
          .join("") +
        "<p>" +
        r.method +
        "</p></section>",
    )
    .join("");
}
for (const [id, target] of [
  ["jumpDaily", "daily"],
  ["jumpMeals", "recipes"],
  ["jumpAsk", "assistant"],
]) {
  $(id).onclick = () => {
    view(false);
    $(target).scrollIntoView({ behavior: "smooth", block: "start" });
  };
}
$("print").onclick = () => window.print();
$("count").onchange = $("portions").onchange = () =>
  planner($("food").value, +$("grams").value);
$("standard").onclick = () => {
  $("grams").value = 100;
  profile();
};
$("medium").onclick = () => {
  $("grams").value = 182;
  profile();
};

function resetChat() {
  context = null;
  historyList = [];
  revision++;
  $("thread").hidden = true;
  $("turns").replaceChildren();
  $("follow").replaceChildren();
  $("query").value = "";
  $("query").placeholder = "Ask about this serving…";
  set("answer", "");
}
$("clearChat").onclick = resetChat;
function renderThread() {
  $("thread").hidden = false;
  const recipe = context.mode === "recipe";
  set(
    "topic",
    context.food +
      "   /   " +
      (recipe
        ? "RECIPE"
        : context.weight + " g   /   " + context.topic.toUpperCase()),
  );
  const turns = $("turns");
  turns.replaceChildren();
  for (const msg of historyList) {
    const item = document.createElement("div");
    item.className = "turn";
    item.innerHTML =
      '<div class="bubble"></div><div class="reply"><label></label><p></p><details><summary>Evidence & calculation</summary><div></div></details></div>';
    item.querySelector(".bubble").textContent = msg.q;
    item.querySelector("label").textContent = msg.follow
      ? "CONTEXT USED"
      : "NUTRIVISION";
    item.querySelector("p").textContent = msg.text;
    item.querySelector("details div").textContent =
      msg.proof + " · " + msg.raw + " → " + msg.route;
    turns.append(item);
  }
  turns.scrollTop = turns.scrollHeight;
  $("follow").replaceChildren();
  for (const q of recipe
    ? ["For two people?", "For four people?"]
    : [
        "What about two?",
        "And over a week?",
        "And vitamin C?",
        "Which has more?",
      ]) {
    const b = document.createElement("button");
    b.textContent = q;
    b.onclick = () => {
      choose(q);
      $("send").click();
    };
    $("follow").append(b);
  }
}

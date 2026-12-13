// Everything is already in the HTML, so filtering also works from a local file.
(() => {
  const query = document.querySelector("#query");
  const kind = document.querySelector("#kind");
  const status = document.querySelector(".status");
  const clear = document.querySelector("#clear");
  const links = [...document.querySelectorAll(".survey-nav a")];
  const sections = [...document.querySelectorAll("section.survey")];
  const saved = history.state?.library;
  let survey = saved?.survey || "all";
  query.value = saved?.query || "";
  kind.value = saved?.kind || "";

  function filter() {
    const library = {survey, query: query.value, kind: kind.value};
    history.replaceState({...history.state, library}, "");
    const terms = query.value.trim().toLowerCase().split(/\s+/);
    let total = 0;
    for (const section of sections) {
      const name = section.getAttribute("aria-label").toLowerCase();
      const include = survey === "all" || survey === section.id;
      let count = 0;
      for (const row of section.querySelectorAll(".entry")) {
        const text = name + " " + row.textContent.toLowerCase();
        row.hidden = !include || (kind.value && kind.value !== row.dataset.kind) ||
          !terms.every(term => text.includes(term));
        if (!row.hidden) count++;
      }
      section.hidden = count === 0;
      total += count;
    }
    links.forEach(link => {
      link.setAttribute("aria-current", String(survey === link.dataset.filter));
    });
    status.hidden = !query.value && !kind.value && survey === "all";
    document.querySelector("#count").textContent = total
      ? total + (total === 1 ? " notebook" : " notebooks")
      : "No matches. Try a different topic or survey.";
  }

  function choose(value) {
    survey = value;
    filter();
    const list = document.querySelector(".collection");
    if (list.getBoundingClientRect().top < 0) list.scrollIntoView();
  }

  links.forEach(link => link.addEventListener("click", e => {
    e.preventDefault();
    choose(link.dataset.filter);
  }));
  query.addEventListener("input", filter);
  kind.addEventListener("change", filter);
  clear.addEventListener("click", () => {
    query.value = "";
    kind.value = "";
    choose("all");
    query.focus();
  });
  document.querySelector(".tools").hidden = false;
  filter();
})();

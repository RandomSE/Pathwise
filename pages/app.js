var reportHtml = "";

function setStatus(text) {
  var node = document.getElementById("boot-status");
  if (node) {
    node.textContent = text;
  }
}

function selectedModifiers() {
  var boxes = document.querySelectorAll("#modifiers input[type=checkbox]:checked");
  var ids = [];
  for (var i = 0; i < boxes.length; i++) {
    ids.push(boxes[i].value);
  }
  return ids;
}

function refreshDoor() {
  if (!window.pathwiseBoot) {
    return;
  }
  var seed = document.getElementById("seed-code").value;
  var name = document.getElementById("candidate-name").value;
  var state = JSON.parse(window.pathwiseBoot.door_state_json(seed, name));
  var nameLabel = document.getElementById("name-label");
  nameLabel.hidden = !state.name_visible;
  var play = document.getElementById("play-button");
  play.disabled = state.play_disabled;
  play.textContent = state.play_label;
  var address = document.getElementById("recruiter-address");
  if (state.email) {
    address.hidden = false;
    address.textContent = "Recruiter address: " + state.email;
  } else {
    address.hidden = true;
    address.textContent = "";
  }
}

function fillModifiers() {
  var choices = JSON.parse(window.pathwiseBoot.modifier_choices_json());
  var root = document.getElementById("modifiers");
  root.textContent = "";
  for (var i = 0; i < choices.length; i++) {
    var label = document.createElement("label");
    var box = document.createElement("input");
    box.type = "checkbox";
    box.value = choices[i].id;
    label.appendChild(box);
    label.appendChild(document.createTextNode(" " + choices[i].title));
    root.appendChild(label);
  }
}

function copyShare() {
  var status = document.getElementById("create-status");
  var email = document.getElementById("recruiter-email").value;
  var rounds = document.getElementById("rounds").value;
  var preset = document.getElementById("preset").value;
  var code;
  try {
    code = window.pathwiseBoot.create_share(email, rounds, preset, JSON.stringify(selectedModifiers()));
  } catch (err) {
    status.textContent = "Enter an email with one @ and a dot in the domain.";
    return;
  }
  var box = document.getElementById("share-code");
  box.value = code;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(code).then(function () {
      status.textContent = "Copied.";
    }, function () {
      box.select();
      status.textContent = "The code is in the box.";
    });
  } else {
    box.select();
    status.textContent = "The code is in the box.";
  }
}

function showResults(payload) {
  reportHtml = payload.html || "";
  var section = document.getElementById("results");
  section.hidden = false;
  var address = document.getElementById("results-address");
  var link = document.getElementById("mailto-link");
  var draft = document.getElementById("mail-draft");
  if (payload.email) {
    address.hidden = false;
    address.textContent = "Recruiter address: " + payload.email;
  } else {
    address.hidden = true;
    address.textContent = "";
  }
  if (payload.email && payload.mailtoUrl && !payload.overflow) {
    link.hidden = false;
    link.href = payload.mailtoUrl;
    draft.hidden = true;
    draft.value = "";
  } else if (payload.email && payload.overflow) {
    link.hidden = true;
    link.removeAttribute("href");
    draft.hidden = false;
    draft.value = payload.draft || "";
  } else {
    link.hidden = true;
    link.removeAttribute("href");
    draft.hidden = true;
    draft.value = "";
  }
}

function downloadReport() {
  if (!reportHtml) {
    return;
  }
  var blob = new Blob([reportHtml], {type: "text/html"});
  var url = URL.createObjectURL(blob);
  var link = document.createElement("a");
  link.href = url;
  link.download = "pathwise-results.html";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

window.pathwiseSessionFinished = function (raw) {
  showResults(JSON.parse(raw));
};

async function installPagesPackages(pyodide) {
  await pyodide.loadPackage("micropip");
  await pyodide.loadPackage("pillow");
  var micropip = pyodide.pyimport("micropip");
  var text = await (await fetch("requirements-pages.txt")).text();
  var lines = text.split("\n");
  var packages = [];
  for (var i = 0; i < lines.length; i++) {
    var line = lines[i].trim();
    if (!line || line.charAt(0) === "#") {
      continue;
    }
    packages.push(line);
  }
  await micropip.install(packages);
}

async function loadGameSource(pyodide) {
  var response = await fetch("pathwise-src.zip");
  if (!response.ok) {
    throw new Error("Game source zip is missing.");
  }
  var buffer = await response.arrayBuffer();
  await pyodide.unpackArchive(buffer, "zip");
}

async function boot() {
  setStatus("Loading Pyodide...");
  var pyodide = await loadPyodide({
    indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.4/full/"
  });
  setStatus("Loading the game libraries...");
  await installPagesPackages(pyodide);
  setStatus("Loading Pathwise...");
  await loadGameSource(pyodide);
  var bootSrc = await (await fetch("boot.py")).text();
  pyodide.FS.writeFile("boot.py", bootSrc);
  window.pyodide = pyodide;
  window.pathwiseBoot = pyodide.pyimport("boot");
  fillModifiers();
  refreshDoor();
  document.getElementById("seed-code").addEventListener("input", refreshDoor);
  document.getElementById("candidate-name").addEventListener("input", refreshDoor);
  document.getElementById("create-code").addEventListener("click", copyShare);
  document.getElementById("play-button").addEventListener("click", function () {
    var seed = document.getElementById("seed-code").value;
    var name = document.getElementById("candidate-name").value;
    window.pathwiseBoot.begin_play(seed, name);
  });
  document.getElementById("download-report").addEventListener("click", downloadReport);
  setStatus("Starting the game...");
  window.pathwiseBoot.start_window();
  setTimeout(function () {
    var err = window.pathwiseBoot.loop_error();
    if (err) {
      setStatus(err);
    }
  }, 1500);
}

boot().catch(function (err) {
  setStatus(String(err && err.message ? err.message : err));
});

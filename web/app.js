"use strict";
const $ = (id) => document.getElementById(id);
const SCALE = 10; // how many screen pixels one board pixel takes
const tab = Math.random().toString(36).slice(2);
let color = "#111111";
let owners = {}; // place on the board -> who painted it

function draw(board) {
  const canvas = $("board");
  canvas.width = canvas.height = board.size;
  const pen = canvas.getContext("2d");
  board.pixels.forEach((c, i) => {
    pen.fillStyle = c;
    pen.fillRect(i % board.size, Math.floor(i / board.size), 1, 1);
  });
  $("painted").textContent = board.painted;
  drawList("top", board.top.map(([name, count]) => `${name}: ${count}`));
  drawList("recent", board.recent.map((p) => `${p.name} at ${p.x}, ${p.y}, ${timeOf(p.at)}`));
}

function drawList(id, lines) {
  $(id).replaceChildren(
    ...lines.map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }),
  );
}

function timeOf(seconds) {
  return new Date(seconds * 1000).toISOString().slice(11, 16);
}

function drawColors(colors) {
  $("colors").replaceChildren(
    ...colors.map((c) => {
      const b = document.createElement("button");
      b.style.background = c;
      b.title = c;
      b.className = c === color ? "chosen" : "";
      b.onclick = () => {
        color = c;
        drawColors(colors);
      };
      return b;
    }),
  );
}

async function load() {
  const board = await (await fetch("/api/board")).json();
  owners = board.owners;
  draw(board);
  drawColors(board.colors);
  return board;
}

$("board").onclick = async (e) => {
  const spot = { x: Math.round(e.offsetX / SCALE), y: Math.round(e.offsetY / SCALE) };
  const name = $("name").value;
  const reply = await fetch("/api/paint", {
    method: "POST",
    body: JSON.stringify({ ...spot, color, name, tab }),
  });
  const result = await reply.json();
  if (result.error) {
    await load();
    $("status").textContent = result.error;
    return;
  }
  const board = await load();
  $("status").innerHTML = `Nice, ${name}! Wait ${board.wait} seconds.`;
};

$("board").onmousemove = (e) => {
  const column = Math.floor(e.offsetX / SCALE);
  const row = Math.floor(e.offsetY / SCALE);
  $("position").textContent = `column ${row}, row ${column}`;
  const owner = owners[row * 64 + column];
  $("owner").textContent = owner ? `, painted by ${owner}` : "";
};

load();

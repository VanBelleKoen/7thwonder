document.addEventListener("DOMContentLoaded", () => {
  const addPlayerButton = document.getElementById("add-player");
  const template = document.getElementById("player-row-template");
  const tableBody = document.querySelector("#players-table tbody");

  if (addPlayerButton && template && tableBody) {
    addPlayerButton.addEventListener("click", () => {
      const clone = template.content.cloneNode(true);
      tableBody.appendChild(clone);
    });
  }
});

const dayCounter = document.querySelector("[data-date]");

if (dayCounter) {
  const startDate = new Date(`${dayCounter.dataset.date}T00:00:00`);
  const today = new Date();
  const diff = today - startDate;
  const days = Math.max(0, Math.floor(diff / 86400000));
  document.querySelector("#daysTogether").textContent = `${days} dias`;
}

const shareButton = document.querySelector("#shareButton");

if (shareButton) {
  shareButton.addEventListener("click", async () => {
    const shareData = {
      title: document.title,
      text: "Preparei uma surpresa para voce.",
      url: window.location.href,
    };

    if (navigator.share) {
      await navigator.share(shareData);
      return;
    }

    await navigator.clipboard.writeText(window.location.href);
    shareButton.textContent = "Link copiado";
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const pickers = document.querySelectorAll("[data-permission-picker]");

  pickers.forEach((picker) => {
    const searchInput = picker.querySelector("[data-permission-search]");
    const items = Array.from(picker.querySelectorAll("[data-permission-item]"));
    const countNode = picker.querySelector("[data-permission-count]");

    const updateVisibleCount = () => {
      const visibleItems = items.filter((item) => item.style.display !== "none");
      const checkedItems = items.filter((item) => {
        const checkbox = item.querySelector("input[type='checkbox']");
        return checkbox && checkbox.checked;
      });
      if (countNode) {
        countNode.textContent = `${visibleItems.length} ta ko'rinmoqda, ${checkedItems.length} ta tanlangan`;
      }
    };

    const applyFilter = () => {
      const query = (searchInput?.value || "").trim().toLowerCase();
      items.forEach((item) => {
        const text = item.textContent.toLowerCase();
        item.style.display = !query || text.includes(query) ? "" : "none";
      });
      updateVisibleCount();
    };

    searchInput?.addEventListener("input", applyFilter);
    picker.addEventListener("change", updateVisibleCount);
    applyFilter();
  });
});

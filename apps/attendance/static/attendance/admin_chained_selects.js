(function () {
  function getSelect(name) {
    return document.getElementById("id_" + name);
  }

  function setOptions(select, results, selectedValue) {
    if (!select) return;

    select.innerHTML = "";

    var emptyOption = document.createElement("option");
    emptyOption.value = "";
    emptyOption.textContent = "---------";
    select.appendChild(emptyOption);

    results.forEach(function (item) {
      var option = document.createElement("option");
      option.value = String(item.id);
      option.textContent = item.label;
      if (selectedValue && String(selectedValue) === String(item.id)) {
        option.selected = true;
      }
      select.appendChild(option);
    });
  }

  function loadOptions(selectName, parentName) {
    var select = getSelect(selectName);
    var parent = getSelect(parentName);
    if (!select || !parent) return Promise.resolve();

    var url = select.dataset.chainedUrl;
    if (!url) return Promise.resolve();

    var selectedValue = select.dataset.selectedValue || select.value;
    if (!parent.value) {
      setOptions(select, [], "");
      select.dataset.selectedValue = "";
      return Promise.resolve();
    }

    var queryParam = parentName === "region" ? "region" : "colony";
    return fetch(url + "?" + new URLSearchParams([[queryParam, parent.value]]), {
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" }
    })
      .then(function (response) { return response.json(); })
      .then(function (data) {
        setOptions(select, data.results || [], selectedValue);
      });
  }

  function setup() {
    var region = getSelect("region");
    var colony = getSelect("colony");
    var object = getSelect("object");

    if (!region || !colony || !object) return;

    colony.dataset.selectedValue = colony.value;
    object.dataset.selectedValue = object.value;

    region.addEventListener("change", function () {
      colony.dataset.selectedValue = "";
      object.dataset.selectedValue = "";
      loadOptions("colony", "region").then(function () {
        setOptions(object, [], "");
      });
    });

    colony.addEventListener("change", function () {
      object.dataset.selectedValue = "";
      loadOptions("object", "colony");
    });

    loadOptions("colony", "region").then(function () {
      return loadOptions("object", "colony");
    });
  }

  document.addEventListener("DOMContentLoaded", setup);
})();

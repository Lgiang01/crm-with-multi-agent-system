document.addEventListener("DOMContentLoaded", function(event) {
  // Trigger Read the Docs' search addon instead of Material MkDocs default
  const searchInput = document.querySelector(".md-search__input");
  searchInput?.addEventListener("focus", () => {
    document.dispatchEvent(new CustomEvent("readthedocs-search-show"));
  });
});


// Use CustomEvent to generate the version selector
document.addEventListener(
        "readthedocs-addons-data-ready",
        function (event) {
          const config = event.detail.data();
          const versioning = `
<div class="md-version">
  <button class="md-version__current" aria-label="Select version">
    ${config.versions.current.slug}
  </button>

  <ul class="md-version__list">
  ${ config.versions.active.map(
    (version) => `
    <li class="md-version__item">
      <a href="${ version.urls.documentation }" class="md-version__link">
        ${ version.slug }
      </a>
            </li>`).join("\n")}
  </ul>
</div>`;

          document.querySelector(".md-header__topic").insertAdjacentHTML("beforeend", versioning);
 });
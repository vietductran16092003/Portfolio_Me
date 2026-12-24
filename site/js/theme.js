// Apply a saved theme before the stylesheet loads to avoid a flash on page load.
(() => {
  const key = "portfolio-theme";
  let savedTheme = null;
  try {
    savedTheme = localStorage.getItem(key);
  } catch (error) {
    console.warn("Could not read the saved portfolio theme.", error);
  }

  if (savedTheme === "light" || savedTheme === "dark") {
    document.documentElement.dataset.theme = savedTheme;
    document.documentElement.style.colorScheme = savedTheme;
  }

  window.setPortfolioTheme = theme => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    try {
      localStorage.setItem(key, theme);
    } catch (error) {
      console.warn("Could not save the portfolio theme.", error);
    }
  };
})();

/* project.js */

htmx.onLoad(function(target) {
  const selects = target.querySelectorAll('.searchable-select');
  const elements = Array.from(selects);

  if (target.matches && target.matches('.searchable-select')) {
    elements.push(target);
  }

  elements.forEach((el) => {
    if (!el.classList.contains('tomselected')) {
      const modalParent = el.closest('.modal');

      new TomSelect(el, {
        create: false,
        maxOptions: 20,
        dropdownParent: modalParent ? modalParent.querySelector('.modal-content') : "body",
        sortField: {
          field: "text",
          direction: "asc"
        }
      });
    }
  });
});

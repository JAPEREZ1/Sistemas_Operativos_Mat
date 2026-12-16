// Confirmación antes de eliminar y cierre de mensajes flash.
(function () {
  "use strict";

  // Confirmar acciones destructivas (formularios con data-confirm).
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var mensaje = form.getAttribute("data-confirm") || "¿Seguro que deseas continuar?";
      if (!window.confirm(mensaje)) {
        event.preventDefault();
      }
    });
  });

  // Botón para cerrar mensajes.
  document.querySelectorAll(".alert-close").forEach(function (boton) {
    boton.addEventListener("click", function () {
      var alerta = boton.closest(".alert");
      if (alerta) {
        alerta.remove();
      }
    });
  });

  // Ocultar automáticamente los mensajes de éxito después de 6 segundos.
  document.querySelectorAll(".alert-success").forEach(function (alerta) {
    window.setTimeout(function () {
      alerta.style.transition = "opacity 0.3s ease";
      alerta.style.opacity = "0";
      window.setTimeout(function () {
        alerta.remove();
      }, 320);
    }, 6000);
  });
})();

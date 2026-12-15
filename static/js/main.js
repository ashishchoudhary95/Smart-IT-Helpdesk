/*
 * main.js - small progressive enhancements for the Helpdesk UI.
 * Everything here is optional; the application works without JS.
 */
(function () {
  "use strict";

  // Make whole table rows clickable when they carry a data-href attribute.
  document.addEventListener("click", function (event) {
    var row = event.target.closest("tr.clickable-row");
    if (row && row.dataset.href) {
      window.location.href = row.dataset.href;
    }
  });

  // Client-side validation helpers for the ticket + register forms.
  var ticketForm = document.getElementById("ticketForm");
  if (ticketForm) {
    ticketForm.addEventListener("submit", function (event) {
      var title = (document.getElementById("title").value || "").trim();
      var desc = (document.getElementById("description").value || "").trim();
      var category = document.getElementById("category").value;
      var priority = document.getElementById("priority").value;
      var errors = [];

      if (title.length < 5) errors.push("Subject must be at least 5 characters.");
      if (desc.length < 20) errors.push("Description must be at least 20 characters.");
      if (!category) errors.push("Please choose a category.");
      if (!priority) errors.push("Please choose a priority.");

      if (errors.length) {
        event.preventDefault();
        alert("Please fix the following:\n\n- " + errors.join("\n- "));
      }
    });
  }

  var registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", function (event) {
      var password = document.getElementById("password").value || "";
      var confirm = document.getElementById("confirm").value || "";
      if (password !== confirm) {
        event.preventDefault();
        alert("Passwords do not match.");
      }
    });
  }
})();
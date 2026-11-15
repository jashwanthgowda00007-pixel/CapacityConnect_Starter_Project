// Small client-side enhancement: confirm before signing out is intentionally omitted
// so navigation remains predictable for first-time users.
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('input[type="url"]').forEach((field) => {
    field.addEventListener('change', () => {
      if (field.value && !/^https?:\/\//i.test(field.value)) {
        field.setCustomValidity('Please enter a link beginning with http:// or https://');
      } else {
        field.setCustomValidity('');
      }
    });
  });
});

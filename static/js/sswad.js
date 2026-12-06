// Shop/cart forms do a full POST + redirect, so it puts the page back where it was before the click.
document.querySelectorAll("form.keep").forEach((form) => {
  form.addEventListener("submit", () => {
    sessionStorage.setItem("scrollY", window.scrollY);
  });
});

const savedY = sessionStorage.getItem("scrollY");
if (savedY !== null) {
  window.scrollTo(0, Number(savedY));
  sessionStorage.removeItem("scrollY");
}

document.querySelectorAll("form.ask").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    Swal.fire({
      title: "Are you sure?",
      showCancelButton: true,
      confirmButtonText: "Yes",
      cancelButtonText: "No",
      confirmButtonColor: "#1565c0",
      cancelButtonColor: "#1565c0",
    }).then((result) => {
      if (result.isConfirmed) {
        form.submit();
      }
    });
  });
});

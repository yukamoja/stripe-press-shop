document.addEventListener("DOMContentLoaded", async () => {
  const form = document.getElementById("payment-form");
  if (!form) return;

  const publishableKey = form.dataset.publishableKey;
  const itemId = form.dataset.itemId;
  const submitButton = document.getElementById("submit");
  const buttonText = document.getElementById("button-text");
  const messageContainer = document.getElementById("payment-message");

  function showMessage(text) {
    messageContainer.textContent = text;
    messageContainer.classList.remove("d-none");
  }

  const stripe = Stripe(publishableKey);

  const response = await fetch("/create-payment", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ item: itemId }),
  });
  const data = await response.json();

  if (!response.ok) {
    showMessage(data.error || "Failed to initialize payment");
    return
  }

  const elements = stripe.elements({ clientSecret: data.clientSecret });
  const paymentElement = elements.create("payment");
  paymentElement.mount("#payment-element");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    submitButton.disabled = true;
    const originalText = buttonText.innerHTML;
    buttonText.textContent = "Processing...";
    messageContainer.classList.add("d-none");

    const email = document.getElementById("email").value;

    const { error } = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: `${window.location.origin}/success`,
        ...(email ? { receipt_email: email } : {}),
      },
    });

    if (error) {
      showMessage(error.message);
      submitButton.disabled = false;
      buttonText.innerHTML = originalText;
    }
  });
});
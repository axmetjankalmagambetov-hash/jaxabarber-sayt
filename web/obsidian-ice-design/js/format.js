// Price as the page shows it: thin spaces between thousands, then the currency word (120 000 so'm).
export function formatPrice(amount, currency) {
  const spaced = String(Math.round(amount)).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202F');
  return `${spaced}\u00A0${currency}`;
}

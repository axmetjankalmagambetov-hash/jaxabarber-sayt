/**
 * Jaxa Barber 2.1 (Obsidian Ice) — Interactive Main Controller
 *  - Split Hero with Interactive 3D Barber Chair (Three.js PBR, slow auto-spin + 360° drag)
 *  - Collapsible Header Language Dropdown + Personal Cabinet (Login / Register / Profile)
 *  - Compact Icon Navigation Drawer
 *  - Compact Advantages, Simplified Masters Cards + Enhanced Master Profile Modal (with working hours)
 *  - Compact Mobile-First Works Gallery (Photo + Master Name Top Only -> Lightbox)
 *  - Streamlined Shop: Compact Bundles -> Detail Modal, Collapsible Mobile Filters (no Hair Picker),
 *    Minimal Product Cards -> True 3D Front & Back Product Modal (Three.js)
 *  - Creative 3-Step Delivery Timeline + Structured Footer + Subtle Cursor Glow
 */
import { LANGS, HTML_LANG, LANG_NAMES, STRINGS } from '../data/i18n.js';
import { WHY_US } from '../data/catalog.js';
import { loadCatalog } from './data-source.js';
import { formatPrice } from './format.js';
import { safeUrl } from './safe.js';
import {
  KeyKeeper, MAX_QTY, getJson, keepKnown, leadBody, orderBody, orderLink, postJson, previewFee, readCart,
  saveToken, validateForm, writeCart,
  payCard,
  receiptProblem,
  readReceipt,
} from './checkout.js';
import { initMacroClipper } from './macro-clipper.js';
import { api as accountApi, createAccount, sendEvent } from './account.js';
import { createReviews } from './reviews.js';
import { productMediaView } from './product-media-view.js';
// three.js (~670 KB) is loaded lazily: the hero chair after the page has loaded and gone idle, the product
// viewer on the first product modal. The first screen on a phone no longer waits for it.

const WHY_ICONS = {
  scissors:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/></svg>',
  shield:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>',
  droplet:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>',
  clock:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>',
  tag:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/></svg>',
  spark:
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/></svg>',
};

const DELIVERY_ICONS = [
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7V5a3 3 0 0 1 6 0v2"/></svg>',
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>',
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
];

// Catalog data: filled by boot() from the API (or the cached / snapshot copy), see js/data-source.js.
// The names are the old catalog.js constants, so the render functions read them as before.
let SALON_INFO = {};
let HIGHLIGHTS = [];
let MASTERS = [];
let WORK_CATEGORIES = [];
let PORTFOLIO_WORKS = [];
let BUNDLES = [];
let SHOP_CATEGORIES = [];
let PRODUCTS = [];
let COURSES = [];
let catalogReady = false;

let CATEGORY_NAMES = { product: {}, work: {} };

/**
 * The admin may fill one language only: an empty ru/en (or uz/qq) shows the text of the other filled language.
 * Every {qq, uz, ru, en} object in the catalog gets its empty languages filled in place (lists too).
 */
function fillLanguages(node) {
  if (Array.isArray(node)) { node.forEach(fillLanguages); return; }
  if (!node || typeof node !== 'object') return;
  const keys = Object.keys(node);
  if (keys.length && keys.every((k) => LANGS.includes(k))) {
    const empty = (v) => v === null || v === undefined || v === '' || (Array.isArray(v) && !v.length);
    const from = ['qq', 'uz', 'ru', 'en'].map((l) => node[l]).find((v) => !empty(v));
    if (from !== undefined) LANGS.forEach((l) => { if (empty(node[l])) node[l] = from; });
    return;
  }
  keys.forEach((k) => fillLanguages(node[k]));
}

function categoryLabel(kind, id, fallback) {
  const own = (CATEGORY_NAMES[kind] || {})[id];
  return (own && own[state.lang]) || fallback || id;
}

function applyCatalog(data) {
  fillLanguages(data);
  CATEGORY_NAMES = data.categoryNames || { product: {}, work: {} };
  SALON_INFO = data.salon;
  HIGHLIGHTS = data.highlights;
  MASTERS = data.masters;
  WORK_CATEGORIES = data.workCategories;
  PORTFOLIO_WORKS = data.works;
  BUNDLES = data.bundles;
  SHOP_CATEGORIES = data.shopCategories;
  PRODUCTS = data.products;
  COURSES = data.courses;
  state.selectedServices = Object.fromEntries(
    MASTERS.filter((m) => m.services.length).map((m) => [m.id, m.services[0].id])
  );
  catalogReady = true;
  // index.html carries the same links as its no-JS fallback; the catalog (later: the admin) wins.
  if (u(SALON_INFO.shopUrl)) els.footerCtaBtn.href = u(SALON_INFO.shopUrl);
  if (u(SALON_INFO.bookingUrl)) {
    els.heroBookCta.href = u(SALON_INFO.bookingUrl);
    if (els.btabBookLink) els.btabBookLink.href = u(SALON_INFO.bookingUrl);
  }
}

// Every href/src that comes from data goes through here: a bad URL becomes '' (attribute left empty).
function u(url) {
  return safeUrl(url, { allowHosts: ['t.me', SALON_INFO.mediaHost] }) || '';
}

// The old fake cabinet kept accounts with plaintext passwords in these keys: wiped on every boot (stage 0).
const OLD_ACCOUNT_KEYS = ['jaxa_barber_users_v1', 'jaxa_barber_session_v1'];

const state = {
  lang: 'qq',
  fpsVisible: false,
  langDropdownOpen: false,
  drawerOpen: false,
  cartOpen: false,
  accountOpen: false,
  filterDrawerOpen: false,
  productModalId: null,
  bundleModalId: null,
  courseModalId: null,
  masterModalId: null,
  lightboxWorkId: null,
  reducedMotion: Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches),
  selectedServices: {}, // master id -> chosen service id (set when the catalog arrives)
  // Portfolio filters
  workCategory: 'all',
  workMaster: 'all',
  // Shop filters
  searchQuery: '',
  sort: 'featured',
  viewMode: 'grid',
  collection: 'all',
  category: 'all',
  inStockOnly: false,
  favoritesOnly: false,
  favorites: new Set(),
  // Cart
  cart: [],
  cartRestored: false, // the saved cart is read once the catalog is known; nothing is saved before that
  deliveryMethod: 'pickup',
  // Checkout / course sign-up sheet
  checkoutOpen: false,
  checkoutMode: 'order', // 'order' | 'lead'
  checkoutView: 'form', // 'form' | 'thanks'
  leadCourseId: null,
  siteConfig: null,
  payMethod: 'card', // pay step: 'card' | 'cash' (stage 5b)
  receipt: null, // {type, data, name, id} once the customer picks the receipt picture
  receiptSeq: 0,
  sending: false,
  lastResult: null,
};

const orderKeys = new KeyKeeper();
const leadKeys = new KeyKeeper();

let clipperController = null;
let chair3dController = null;
let product3dViewer = null;
let product3dLoading = null; // Promise of the product-3d.js module while it loads
let productMedia = null; // stage 7: spin / photo view of the open product (null = the 3D viewer shows it)

function loadProduct3DViewer() {
  if (!product3dLoading) {
    product3dLoading = import('./product-3d.js').catch((err) => {
      product3dLoading = null; // a later modal open may retry; the photo stays meanwhile
      console.warn('3D product viewer unavailable:', err);
      return null;
    });
  }
  return product3dLoading;
}

function loadHeroChair() {
  const start = () => {
    import('./chair-3d.js')
      .then(({ initHeroChair3D }) => {
        chair3dController = initHeroChair3D(els.heroChairStage);
        if (chair3dController) chair3dController.setReducedMotion(state.reducedMotion);
      })
      .catch((err) => console.warn('3D chair unavailable:', err)); // the hero stays usable without it
  };
  const whenIdle = () => {
    if ('requestIdleCallback' in window) window.requestIdleCallback(start, { timeout: 1500 });
    else window.setTimeout(start, 1500);
  };
  if (document.readyState === 'complete') whenIdle();
  else window.addEventListener('load', whenIdle, { once: true });
}

const $ = (id) => document.getElementById(id);

const els = {
  html: document.documentElement,
  bgCanvas: $('bg-clipper-canvas'),
  fpsOverlay: $('fps-overlay'),
  // Header
  menuBtn: $('menu-btn'),
  navLinkWhy: $('nav-link-why'),
  navLinkMasters: $('nav-link-masters'),
  navLinkCourses: $('nav-link-courses'),
  navLinkWorks: $('nav-link-works'),
  navLinkShop: $('nav-link-shop'),
  navLinkDelivery: $('nav-link-delivery'),
  langDropdown: $('lang-dropdown'),
  langDropdownBtn: $('lang-dropdown-btn'),
  langDropdownMenu: $('lang-dropdown-menu'),
  langCurrentCode: $('lang-current-code'),
  headerFavBtn: $('header-fav-btn'),
  favCountBadges: Array.from(document.querySelectorAll('[data-fav-count]')),
  cartBtn: $('cart-btn'),
  navCartLabel: $('nav-cart-label'),
  cartCountBadges: Array.from(document.querySelectorAll('[data-cart-count]')),
  headerAccountBtn: $('header-account-btn'),
  navAccountLabel: $('nav-account-label'),
  allLangBtns: Array.from(document.querySelectorAll('[data-lang-btn]')),
  // Hero
  heroAtelierTag: $('hero-atelier-tag'),
  heroTitleLine1: $('hero-title-line1'),
  heroTitleHighlight: $('hero-title-highlight'),
  heroSubtitle: $('hero-subtitle'),
  heroSearchForm: $('hero-search-form'),
  heroSearchInput: $('hero-search-input'),
  heroSearchSubmit: $('hero-search-submit'),
  heroBookCta: $('hero-book-cta'),
  heroBookLabel: $('hero-book-label'),
  heroShopLabel: $('hero-shop-label'),
  heroTrustExp: $('hero-trust-exp'),
  heroTrustHours: $('hero-trust-hours'),
  heroChairStage: $('hero-chair-stage'),
  // Why Us & Highlights
  whyTitle: $('why-title'),
  whySubtitle: $('why-subtitle'),
  whyGrid: $('why-grid'),
  highlightsGrid: $('highlights-grid'),
  // Masters
  mastersTitle: $('masters-title'),
  mastersSubtitle: $('masters-subtitle'),
  mastersGrid: $('masters-grid'),
  // Courses
  coursesTitle: $('courses-title'),
  coursesSubtitle: $('courses-subtitle'),
  coursesGrid: $('courses-grid'),
  // Works
  worksTitle: $('works-title'),
  worksSubtitle: $('works-subtitle'),
  worksCatBar: $('works-cat-bar'),
  worksMasterBar: $('works-master-bar'),
  worksGrid: $('works-grid'),
  worksEmpty: $('works-empty'),
  // Shop
  shopTitle: $('shop-title'),
  shopSubtitle: $('shop-subtitle'),
  shopFoundCount: $('shop-found-count'),
  bundlesHeading: $('bundles-heading'),
  bundlesGrid: $('bundles-grid'),
  shopSearch: $('shop-search'),
  shopFilterToggle: $('shop-filter-toggle'),
  shopFilterBtnLabel: $('shop-filter-btn-label'),
  shopFilterBadge: $('shop-filter-badge'),
  shopFilterDrawer: $('shop-filter-drawer'),
  shopFilterReset: $('shop-filter-reset'),
  shopSort: $('shop-sort'),
  optSortFeatured: $('opt-sort-featured'),
  optSortLow: $('opt-sort-low'),
  optSortHigh: $('opt-sort-high'),
  viewModeBtns: Array.from(document.querySelectorAll('[data-view-mode]')),
  viewGridLabel: $('view-grid-label'),
  viewListLabel: $('view-list-label'),
  colBtns: Array.from(document.querySelectorAll('[data-collection]')),
  colAllBtn: $('col-all-btn'),
  colFeaturedBtn: $('col-featured-btn'),
  colSaleBtn: $('col-sale-btn'),
  colNewBtn: $('col-new-btn'),
  stockToggleBtn: $('stock-toggle-btn'),
  stockToggleLabel: $('stock-toggle-label'),
  categoryBar: $('category-bar'),
  shopGrid: $('shop-grid'),
  shopEmpty: $('shop-empty'),
  // Delivery & Footer & Bottom Bar
  deliveryTitle: $('delivery-title'),
  deliveryGrid: $('delivery-grid'),
  footerTagline: $('footer-tagline'),
  footerNavTitle: $('footer-nav-title'),
  footerSalonTitle: $('footer-salon-title'),
  footerConnectTitle: $('footer-connect-title'),
  flinkWhy: $('flink-why'),
  flinkMasters: $('flink-masters'),
  flinkCourses: $('flink-courses'),
  flinkWorks: $('flink-works'),
  flinkShop: $('flink-shop'),
  flinkDelivery: $('flink-delivery'),
  footerAddress: $('footer-address'),
  footerHours: $('footer-hours'),
  footerCtaBtn: $('footer-cta-btn'),
  footerCtaLabel: $('footer-cta-label'),
  footerCopyright: $('footer-copyright'),
  footerOffer: $('footer-offer'),
  footerPrivacy: $('footer-privacy'),
  btabHome: $('btab-home'),
  btabMasters: $('btab-masters'),
  btabBook: $('btab-book'),
  btabBookLink: document.querySelector('[data-bottom-tab="book"]'),
  btabWorks: $('btab-works'),
  btabShop: $('btab-shop'),
  // Nav Drawer
  drawerBackdrop: $('drawer-backdrop'),
  navDrawer: $('nav-drawer'),
  drawerTitle: $('drawer-title'),
  drawerCloseBtn: $('drawer-close-btn'),
  dnavWhy: $('dnav-why'),
  dnavMasters: $('dnav-masters'),
  dnavCourses: $('dnav-courses'),
  dnavWorks: $('dnav-works'),
  dnavShop: $('dnav-shop'),
  dnavDelivery: $('dnav-delivery'),
  drawerAccountBtn: $('drawer-account-btn'),
  drawerAccountText: $('drawer-account-text'),
  drawerLangLabel: $('drawer-lang-label'),
  drawerFavHeading: $('drawer-fav-heading'),
  drawerFavList: $('drawer-fav-list'),
  drawerAddressValue: $('drawer-address-value'),
  drawerHoursValue: $('drawer-hours-value'),
  // Cart Drawer
  cartBackdrop: $('cart-backdrop'),
  cartDrawer: $('cart-drawer'),
  cartTitle: $('cart-title'),
  cartCloseBtn: $('cart-close-btn'),
  freeShipText: $('free-ship-text'),
  freeShipFill: $('free-ship-fill'),
  cartEmpty: $('cart-empty'),
  cartEmptyTitle: $('cart-empty-title'),
  cartEmptyDesc: $('cart-empty-desc'),
  cartItems: $('cart-items'),
  dmethodBtns: Array.from(document.querySelectorAll('[data-delivery-method]')),
  dmethodPickup: $('dmethod-pickup'),
  dmethodDelivery: $('dmethod-delivery'),
  dmethodOffNotes: [$('dmethod-off-note'), $('co-method-off-note')],
  freeShipBox: $('free-ship-box'),
  cartSubtotalLabel: $('cart-subtotal-label'),
  cartSubtotalValue: $('cart-subtotal-value'),
  cartCheckoutBtn: $('cart-checkout-btn'),
  cartCheckoutNote: $('cart-checkout-note'),
  // Account Modal
  accountModalBackdrop: $('account-modal-backdrop'),
  accountModal: $('account-modal'),
  accountModalTitle: $('account-modal-title'),
  accountModalClose: $('account-modal-close'),
  accountBody: $('account-body'),
  accountFoot: $('account-foot'),
  accountBack: $('account-back'),
  rvTabInfo: $('rv-tab-info'),
  rvTabReviews: $('rv-tab-reviews'),
  modalInfoPane: $('modal-info-pane'),
  modalReviewsPane: $('modal-reviews-pane'),
  mrvTabInfo: $('mrv-tab-info'),
  mrvTabReviews: $('mrv-tab-reviews'),
  masterInfoPane: $('master-info-pane'),
  masterReviewsPane: $('master-reviews-pane'),
  // Master Profile Modal
  masterModalBackdrop: $('master-modal-backdrop'),
  masterModal: $('master-modal'),
  masterModalClose: $('master-modal-close'),
  masterModalBadge: $('master-modal-badge'),
  masterModalRating: $('master-modal-rating'),
  masterModalAva: $('master-modal-ava'),
  masterModalImg: $('master-modal-img'),
  masterModalName: $('master-modal-name'),
  masterModalRole: $('master-modal-role'),
  masterModalHoursLabel: $('master-modal-hours-label'),
  masterModalHoursVal: $('master-modal-hours-val'),
  masterModalSpecs: $('master-modal-specs'),
  masterModalBio: $('master-modal-bio'),
  masterModalServicesHeading: $('master-modal-services-heading'),
  masterModalServices: $('master-modal-services'),
  masterModalWorksHeading: $('master-modal-works-heading'),
  masterModalWorks: $('master-modal-works'),
  masterModalSelName: $('master-modal-sel-name'),
  masterModalSelPrice: $('master-modal-sel-price'),
  masterModalBookBtn: $('master-modal-book-btn'),
  // Course Detail Modal
  courseModalBackdrop: $('course-modal-backdrop'),
  courseModal: $('course-modal'),
  courseModalClose: $('course-modal-close'),
  courseModalBadge: $('course-modal-badge'),
  courseModalFormat: $('course-modal-format'),
  courseModalTitle: $('course-modal-title'),
  courseModalDesc: $('course-modal-desc'),
  courseModalMentorImg: $('course-modal-mentor-img'),
  courseModalMentorName: $('course-modal-mentor-name'),
  courseModalMentorRole: $('course-modal-mentor-role'),
  courseModalLessons: $('course-modal-lessons'),
  courseModalDuration: $('course-modal-duration'),
  courseModalCert: $('course-modal-cert'),
  courseModalPrice: $('course-modal-price'),
  courseModalOldPrice: $('course-modal-oldprice'),
  courseModalProgramHeading: $('course-modal-program-heading'),
  courseModalModules: $('course-modal-modules'),
  courseModalAddBtn: $('course-modal-add-btn'),
  courseModalBuyBtn: $('course-modal-buy-btn'),
  // Bundle Detail Modal
  bundleModalBackdrop: $('bundle-modal-backdrop'),
  bundleModal: $('bundle-modal'),
  bundleModalClose: $('bundle-modal-close'),
  bundleModalBadge: $('bundle-modal-badge'),
  bundleModalSave: $('bundle-modal-save'),
  bundleModalTitle: $('bundle-modal-title'),
  bundleModalDesc: $('bundle-modal-desc'),
  bundleModalPrice: $('bundle-modal-price'),
  bundleModalOldPrice: $('bundle-modal-oldprice'),
  bundleModalIncludesHeading: $('bundle-modal-includes-heading'),
  bundleModalItems: $('bundle-modal-items'),
  bundleModalAddBtn: $('bundle-modal-add-btn'),
  bundleModalOrderBtn: $('bundle-modal-order-btn'),
  // Lightbox Modal
  lightboxBackdrop: $('lightbox-backdrop'),
  lightboxModal: $('lightbox-modal'),
  lightboxClose: $('lightbox-close'),
  lightboxBadge: $('lightbox-badge'),
  lightboxMasterPill: $('lightbox-master-pill'),
  lightboxImg: $('lightbox-img'),
  lightboxPrev: $('lightbox-prev'),
  lightboxNext: $('lightbox-next'),
  lightboxTitle: $('lightbox-title'),
  lightboxDesc: $('lightbox-desc'),
  lightboxProductWrap: $('lightbox-product-wrap'),
  lightboxProdImg: $('lightbox-prod-img'),
  lightboxProdKicker: $('lightbox-prod-kicker'),
  lightboxProdName: $('lightbox-prod-name'),
  lightboxProdPrice: $('lightbox-prod-price'),
  lightboxProdAdd: $('lightbox-prod-add'),
  lightboxBookBtn: $('lightbox-book-btn'),
  // Product 3D Modal
  productModalBackdrop: $('product-modal-backdrop'),
  productModal: $('product-modal'),
  productModalBadge: $('product-modal-badge'),
  modalStockPill: $('modal-stock-pill'),
  productModalClose: $('product-modal-close'),
  modalStage: $('modal-stage'),
  modalAngleTabs: Array.from(document.querySelectorAll('[data-modal-angle]')),
  tabFront: $('tab-front'),
  tabBack: $('tab-back'),
  tabSpin: $('tab-spin'),
  modalTiltHint: $('modal-tilt-hint'),
  productModalTitle: $('product-modal-title'),
  modalProductDesc: $('modal-product-desc'),
  modalProductPrice: $('modal-product-price'),
  modalProductOldPrice: $('modal-product-oldprice'),
  specVolLabel: $('spec-vol-label'),
  modalProductVolume: $('modal-product-volume'),
  specCatLabel: $('spec-cat-label'),
  modalProductCat: $('modal-product-cat'),
  specNotesLabel: $('spec-notes-label'),
  modalProductNotes: $('modal-product-notes'),
  specDelivLabel: $('spec-deliv-label'),
  modalProductDeliv: $('modal-product-deliv'),
  modalFavBtn: $('modal-fav-btn'),
  modalAddCartBtn: $('modal-add-cart-btn'),
  modalOrderLink: $('modal-order-link'),
  // Toast
  toastStack: $('toast-stack'),
  // checkout sheet
  checkoutBackdrop: $('checkout-backdrop'),
  checkoutSheet: $('checkout-sheet'),
  checkoutBack: $('checkout-back'),
  checkoutClose: $('checkout-close'),
  checkoutTitle: $('checkout-title'),
  checkoutForm: $('checkout-form'),
  checkoutCourse: $('checkout-course'),
  coNameLabel: $('co-name-label'),
  coName: $('co-name'),
  coPhoneLabel: $('co-phone-label'),
  coPhone: $('co-phone'),
  coMethodGroup: $('co-method-group'),
  coAddressField: $('co-address-field'),
  coAddressLabel: $('co-address-label'),
  coAddress: $('co-address'),
  coCommentLabel: $('co-comment-label'),
  coComment: $('co-comment'),
  coConsent: $('co-consent'),
  coConsentText: $('co-consent-text'),
  coPolicyLink: $('co-policy-link'),
  coSummary: $('co-summary'),
  coPrelimLabel: $('co-prelim-label'),
  coPrelimValue: $('co-prelim-value'),
  coFeeLabel: $('co-fee-label'),
  coFeeValue: $('co-fee-value'),
  coNote: $('co-note'),
  coFormError: $('co-form-error'),
  coFormErrorText: $('co-form-error-text'),
  coErrorCart: $('co-error-cart'),
  checkoutPay: $('checkout-pay'),
  payStep: $('pay-step'),
  payAmountLabel: $('pay-amount-label'),
  payAmount: $('pay-amount'),
  payFeeNote: $('pay-fee-note'),
  payCardBlock: $('pay-card-block'),
  payCardNumber: $('pay-card-number'),
  payCopy: $('pay-copy'),
  payHolder: $('pay-holder'),
  payStep1: $('pay-step1'),
  payStep2: $('pay-step2'),
  payStep3: $('pay-step3'),
  payFile: $('pay-file'),
  payUpload: $('pay-upload'),
  payUploadLabel: $('pay-upload-label'),
  payUploadHint: $('pay-upload-hint'),
  payPreview: $('pay-preview'),
  payOkLabel: $('pay-ok-label'),
  payFileName: $('pay-file-name'),
  payChange: $('pay-change'),
  payReceiptErr: $('pay-receipt-err'),
  payCashText: $('pay-cash-text'),
  paySwitchAsk: $('pay-switch-ask'),
  paySwitch: $('pay-switch'),
  payFormError: $('pay-form-error'),
  payFormErrorText: $('pay-form-error-text'),
  checkoutFoot: $('checkout-foot'),
  checkoutSubmit: $('checkout-submit'),
  checkoutThanks: $('checkout-thanks'),
  thanksTitle: $('thanks-title'),
  thanksNumberBlock: $('thanks-number-block'),
  thanksNumberLabel: $('thanks-number-label'),
  thanksNumber: $('thanks-number'),
  thanksSummary: $('thanks-summary'),
  thanksContact: $('thanks-contact'),
  thanksFollow: $('thanks-follow'),
  thanksFollowLabel: $('thanks-follow-label'),
  thanksView: $('thanks-view'),
  thanksShop: $('thanks-shop'),
};

function t() {
  return STRINGS[state.lang] || STRINGS.qq;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function syncBodyLock() {
  const locked =
    state.drawerOpen ||
    state.cartOpen ||
    state.checkoutOpen ||
    state.accountOpen ||
    Boolean(state.productModalId) ||
    Boolean(state.bundleModalId) ||
    Boolean(state.courseModalId) ||
    Boolean(state.masterModalId) ||
    Boolean(state.lightboxWorkId);
  document.body.style.overflow = locked ? 'hidden' : '';
}

/* ---------- Toast Notification ---------- */
function showToast(message, { actionLabel = '', onAction = null } = {}) {
  if (!els.toastStack) return;
  const item = document.createElement('div');
  item.className = 'toast-item';
  item.innerHTML = `<span>${escapeHtml(message)}</span>${
    actionLabel ? `<button type="button" class="toast-action">${escapeHtml(actionLabel)}</button>` : ''
  }`;
  if (actionLabel && typeof onAction === 'function') {
    item.querySelector('.toast-action').addEventListener('click', () => {
      onAction();
      item.remove();
    });
  }
  els.toastStack.appendChild(item);
  setTimeout(() => item.remove(), 3200);
}

/* ---------- Language Dropdown ---------- */
function setLangDropdown(open) {
  state.langDropdownOpen = Boolean(open);
  els.langDropdown.classList.toggle('is-open', state.langDropdownOpen);
  els.langDropdownBtn.setAttribute('aria-expanded', state.langDropdownOpen ? 'true' : 'false');
  els.langDropdownMenu.hidden = !state.langDropdownOpen;
}

/* ---------- Cabinet: login through the sales bot + the cabinet (stage 6A, js/account.js) ---------- */
let account = null;
let reviews = null;
let masterReviews = null;

function setupAccount() {
  account = createAccount({
    body: els.accountBody,
    foot: els.accountFoot,
    title: els.accountModalTitle,
    back: els.accountBack,
    t,
    langs: LANGS,
    langNames: LANG_NAMES,
    getLang: () => state.lang,
    setLang: (lang) => {
      if (!LANGS.includes(lang) || lang === state.lang) return;
      state.lang = lang;
      applyLanguage();
    },
    formatPrice: (n) => formatPrice(n, t().meta.currency),
    products: () => PRODUCTS.map((p) => ({ id: p.id, name: p.name[state.lang], price: p.price })),
    openProduct: (slug) => {
      closeAccountModal();
      openProductModal(slug);
    },
    showToast,
    onSession: onAccountSession,
  });
  reviews = createReviews({
    pane: els.modalReviewsPane,
    tabInfo: els.rvTabInfo,
    tabReviews: els.rvTabReviews,
    infoPane: els.modalInfoPane,
    t,
    loggedIn: () => Boolean(account && account.profile),
    openLogin: () => {
      closeProductModal();
      openAccountModal();
    },
    showToast,
  });
  masterReviews = createReviews({
    target: 'master',
    idPrefix: 'mrv',
    pane: els.masterReviewsPane,
    tabInfo: els.mrvTabInfo,
    tabReviews: els.mrvTabReviews,
    infoPane: els.masterInfoPane,
    t,
    loggedIn: () => Boolean(account && account.profile),
    openLogin: () => {
      closeMasterModal();
      openAccountModal();
    },
    showToast,
  });
  els.accountBack.addEventListener('click', () => account.back());
}

let favsMerged = false;
async function onAccountSession(profile) {
  els.headerAccountBtn.classList.toggle('is-logged-in', Boolean(profile));
  if (!profile) {
    favsMerged = false;
    return;
  }
  if (!favsMerged) {
    favsMerged = true; // the favourites kept in this tab join the server's list once after login
    const r = await accountApi.mergeFavs(Array.from(state.favorites));
    if (r.ok && r.data && Array.isArray(r.data.slugs)) {
      state.favorites = new Set(r.data.slugs);
      account.setFavs(r.data.slugs);
      renderFavoritesUI();
      if (catalogReady) renderShopGrid();
    }
  }
  if (state.productModalId && reviews) reviews.reload();
  if (state.masterModalId && masterReviews) masterReviews.reload();
}

function toggleFavorite(pid) {
  const adding = !state.favorites.has(pid);
  if (adding) state.favorites.add(pid);
  else state.favorites.delete(pid);
  if (account && account.profile) {
    (adding ? accountApi.putFav(pid) : accountApi.delFav(pid)).then((r) => {
      if (r.ok) {
        account.setFavs(Array.from(state.favorites));
        return;
      }
      if (adding) state.favorites.delete(pid); // not saved: show the real state
      else state.favorites.add(pid);
      renderFavoritesUI();
      renderShopGrid();
      if (state.productModalId) els.modalFavBtn.classList.toggle('is-fav', state.favorites.has(state.productModalId));
      showToast(t().account.netError);
    });
  }
}

function bookingClick(e) {
  const a = e.target.closest('a[href]');
  if (!a || !catalogReady) return;
  const href = a.getAttribute('href');
  if (!href) return;
  const master = MASTERS.find((m) => m.bookingUrl && u(m.bookingUrl) === href);
  if (master || href === u(SALON_INFO.bookingUrl)) {
    sendEvent('booking_click', { masterSlug: master ? master.id : undefined, lang: state.lang });
  }
}

async function prefillCheckout() {
  if (!account || !account.profile) return;
  const p = account.profile;
  if (!els.coName.value.trim() && p.name) els.coName.value = p.name;
  if (!els.coPhone.value.trim() && p.phone) els.coPhone.value = p.phone;
  if (els.coAddress && !els.coAddress.value.trim()) {
    const list = await account.loadAddresses();
    if (list.length && !els.coAddress.value.trim()) els.coAddress.value = list[0].text;
  }
}
function wipeOldAccounts() {
  try {
    OLD_ACCOUNT_KEYS.forEach((k) => localStorage.removeItem(k));
  } catch {
    /* storage unavailable: nothing was stored either */
  }
}

function renderAccountHeaderUI() {
  const s = t();
  els.navAccountLabel.textContent = s.nav.account;
  els.drawerAccountText.textContent = s.drawer.accountBtn;
}

function renderAccountModal() {
  if (account) account.render();
}

function openAccountModal() {
  if (state.drawerOpen) closeDrawer();
  state.accountOpen = true;
  account.open();
  els.accountModalBackdrop.hidden = false;
  els.accountModal.hidden = false;
  els.headerAccountBtn.setAttribute('aria-expanded', 'true');
  syncBodyLock();
}

function closeAccountModal() {
  state.accountOpen = false;
  if (account) account.close();
  els.accountModalBackdrop.hidden = true;
  els.accountModal.hidden = true;
  els.headerAccountBtn.setAttribute('aria-expanded', 'false');
  syncBodyLock();
}

/* ---------- Cart Helpers ---------- */
function getCartItemInfo(entry) {
  const s = t();
  if (entry.kind === 'course') {
    const c = COURSES.find((x) => x.id === entry.id);
    if (!c) return null;
    return {
      title: c.title[state.lang],
      price: c.price,
      image: c.cover,
      meta: `${c.lessonsCount} ${s.courses.lessonsSuffix} · ${c.format[state.lang]}`,
    };
  }
  if (entry.kind === 'bundle') {
    const b = BUNDLES.find((x) => x.id === entry.id);
    if (!b) return null;
    const firstProd = PRODUCTS.find((p) => p.id === b.productIds[0]);
    return {
      title: b.title[state.lang],
      price: b.price,
      image: firstProd ? firstProd.image : './assets/products/shampoo.webp',
      meta: `${b.productIds.length} × · ${s.shop.bundleSave}`,
    };
  }
  const p = PRODUCTS.find((x) => x.id === entry.id);
  if (!p) return null;
  return {
    title: p.name[state.lang],
    price: p.price,
    image: p.image,
    meta: p.volume,
  };
}

function addToCart(kind, id, { silent = false } = {}) {
  const key = `${kind}:${id}`;
  const existing = state.cart.find((c) => c.key === key);
  if (existing) existing.qty = Math.min(MAX_QTY, existing.qty + 1);
  else state.cart.push({ key, kind, id, qty: 1 });

  renderCart();
  if (!silent) {
    const s = t();
    const toastMsg =
      kind === 'course' ? s.toast.courseAdded : kind === 'bundle' ? s.toast.bundleAdded : s.toast.added;
    showToast(toastMsg, {
      actionLabel: s.toast.openCart,
      onAction: () => openCart(),
    });
  }
}

function changeCartQty(key, delta) {
  const idx = state.cart.findIndex((c) => c.key === key);
  if (idx === -1) return;
  state.cart[idx].qty = Math.min(MAX_QTY, state.cart[idx].qty + delta);
  if (state.cart[idx].qty <= 0) state.cart.splice(idx, 1);
  renderCart();
}

function cartSubtotal() {
  return state.cart.reduce((sum, entry) => {
    const info = getCartItemInfo(entry);
    return sum + (info ? info.price * entry.qty : 0);
  }, 0);
}

/* ---------- Section Renderers ---------- */
function renderWhyUs() {
  const s = t();
  els.whyTitle.textContent = s.whyUs.title;
  els.whySubtitle.textContent = s.whyUs.subtitle;

  els.whyGrid.innerHTML = WHY_US.map(
    (item) => `
    <article class="why-card glow-card tint-${escapeHtml(item.tint)}">
      <span class="why-icon-badge">${WHY_ICONS[item.icon] || WHY_ICONS.spark}</span>
      <div class="why-card-body">
        <h3 class="why-card-title">${escapeHtml(item.title[state.lang])}</h3>
        <p class="why-card-desc">${escapeHtml(item.desc[state.lang])}</p>
      </div>
    </article>`
  ).join('');

}

function renderHighlights() {
  const s = t();
  els.highlightsGrid.innerHTML = HIGHLIGHTS.map(
    (h) => `
    <a href="${escapeHtml(u(h.target))}" class="highlight-card tint-${escapeHtml(h.tint)}">
      <span class="highlight-num tabular-num">${escapeHtml(String(h.countTo))}${escapeHtml(h.suffix)} <small>${escapeHtml(h.unit[state.lang])}</small></span>
      <span class="highlight-label">${escapeHtml(h.label[state.lang])}</span>
    </a>`
  ).join('');
}

function renderMasters() {
  const s = t();
  els.mastersTitle.textContent = s.masters.title;
  els.mastersSubtitle.textContent = s.masters.subtitle;

  // Clean simplified master cards: Large circular photo, Name, Rating, Profile & Book buttons ONLY
  els.mastersGrid.innerHTML = MASTERS.map((m) => {
    const badgeText = m.badgeType === 'ustaz' ? s.meta.ustazBadge : s.meta.sampleBadge;
    const badgeCls = m.badgeType === 'ustaz' ? 'ustaz-badge' : 'sample-badge';
    const avaCls = m.badgeType === 'ustaz' ? 'master-avatar is-ustaz' : 'master-avatar';
    const cardCls = m.badgeType === 'ustaz' ? 'master-card glow-card is-ustaz' : 'master-card glow-card';

    return `
    <article class="${cardCls}" data-open-master="${escapeHtml(m.id)}" tabindex="0" role="button" aria-label="${escapeHtml(m.name)} — ${escapeHtml(s.masters.profileBtn)}">
      <div class="${avaCls}">
        <img src="${escapeHtml(u(m.avatar))}" alt="${escapeHtml(m.name)}" width="136" height="136" loading="lazy" />
      </div>
      <div class="master-badges-row">
        <span class="${badgeCls}">${escapeHtml(badgeText)}</span>
        <span class="rating-pill tabular-num">★ ${escapeHtml(m.rating)}</span>
      </div>
      <h3 class="master-name">${escapeHtml(m.name)}</h3>

      <div class="master-card-actions">
        <button type="button" class="master-profile-trigger" data-open-master-btn="${escapeHtml(m.id)}">
          <span>${escapeHtml(s.masters.profileBtn)}</span>
        </button>
        ${u(m.bookingUrl) ? `<a
          class="pill-cta pill-cta-primary master-book-btn"
          href="${escapeHtml(u(m.bookingUrl))}"
          target="_blank"
          rel="noopener noreferrer"
          data-stop-card
        >
          ${escapeHtml(s.masters.bookBtn)}
        </a>` : `<span class="pill-cta pill-cta-ghost master-book-btn is-soon" role="button" aria-disabled="true" data-stop-card>
          ${escapeHtml(s.masters.soonBtn)}
        </span>`}
      </div>
    </article>`;
  }).join('');
}

function renderCourses() {
  const s = t();
  if (!els.coursesGrid) return;
  els.coursesTitle.textContent = s.courses.title;
  els.coursesSubtitle.textContent = s.courses.subtitle;

  els.coursesGrid.innerHTML = COURSES.map(
    (c) => `
    <button type="button" class="course-card glow-card" data-open-course="${escapeHtml(c.id)}">
      <div class="course-card-thumb">
        <img src="${escapeHtml(u(c.cover))}" alt="${escapeHtml(c.title[state.lang])}" width="320" height="180" loading="lazy" />
        ${c.sample ? `<span class="course-thumb-tag">${escapeHtml(s.meta.sampleBadge)}</span>` : ''}
      </div>
      <div class="course-card-info">
        <div class="course-card-meta">
          <span>${escapeHtml(c.format[state.lang])}</span>
          <span aria-hidden="true">·</span>
          <span class="tabular-num">${escapeHtml(c.lessonsCount)} ${escapeHtml(s.courses.lessonsSuffix)}</span>
        </div>
        <h3 class="course-card-title">${escapeHtml(c.title[state.lang])}</h3>
        <div class="course-card-foot">
          <div class="course-price-wrap">
            <strong class="course-price-now tabular-num">${escapeHtml(formatPrice(c.price, s.meta.currency))}</strong>
            ${c.oldPrice ? `<span class="course-price-old tabular-num">${escapeHtml(formatPrice(c.oldPrice, s.meta.currency))}</span>` : ''}
          </div>
          <span class="course-open-hint">${escapeHtml(s.courses.detailsHint)} ›</span>
        </div>
      </div>
    </button>`
  ).join('');
}

function filteredWorks() {
  return PORTFOLIO_WORKS.filter((w) => {
    if (state.workCategory !== 'all' && w.category !== state.workCategory) return false;
    if (state.workMaster !== 'all' && w.masterId !== state.workMaster) return false;
    return true;
  });
}

function renderWorks() {
  const s = t();
  els.worksTitle.textContent = s.works.title;
  els.worksSubtitle.textContent = s.works.subtitle;

  const catLabels = {
    all: s.works.catAll,
    fade: s.works.catFade,
    classic: s.works.catClassic,
    beard: s.works.catBeard,
    kids: s.works.catKids,
  };

  els.worksCatBar.innerHTML = WORK_CATEGORIES.map(
    (cid) => `
    <button
      type="button"
      class="col-pill${state.workCategory === cid ? ' is-active' : ''}"
      data-work-cat="${escapeHtml(cid)}"
      aria-pressed="${state.workCategory === cid ? 'true' : 'false'}"
    >${escapeHtml(categoryLabel('work', cid, catLabels[cid]))}</button>`
  ).join('');

  els.worksMasterBar.innerHTML = [
    `<button type="button" class="col-pill${state.workMaster === 'all' ? ' is-active' : ''}" data-work-master="all" aria-pressed="${state.workMaster === 'all' ? 'true' : 'false'}">${escapeHtml(s.works.masterAll)}</button>`,
    ...MASTERS.map(
      (m) => `
      <button
        type="button"
        class="col-pill${state.workMaster === m.id ? ' is-active' : ''}"
        data-work-master="${escapeHtml(m.id)}"
        aria-pressed="${state.workMaster === m.id ? 'true' : 'false'}"
      >${escapeHtml(m.name)}</button>`
    ),
  ].join('');

  const list = filteredWorks();
  els.worksEmpty.textContent = s.works.empty;
  els.worksEmpty.hidden = list.length > 0;

  // Compact photo-only gallery cards: ONLY Master Name at top (no bottom info body!)
  els.worksGrid.innerHTML = list
    .map((w) => {
      const master = MASTERS.find((m) => m.id === w.masterId);
      return `
      <article class="work-card">
        <button type="button" class="work-media-btn" data-open-lightbox="${escapeHtml(w.id)}" aria-label="${escapeHtml(w.title[state.lang])} — ${escapeHtml(s.works.zoomAria)}">
          <img src="${escapeHtml(u(w.image))}" alt="${escapeHtml(w.title[state.lang])}" width="400" height="432" loading="lazy" />
          <span class="work-top-bar">
            <span class="work-master-chip">${escapeHtml(master ? master.name : '')}</span>
          </span>
          <span class="work-zoom-hint" aria-hidden="true">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </span>
        </button>
      </article>`;
    })
    .join('');
}

function renderBundles() {
  const s = t();
  els.bundlesHeading.textContent = s.shop.bundlesTitle;

  // Compact bundle cards -> tap opens Bundle Detail Modal with full items, Add to Cart & Order
  els.bundlesGrid.innerHTML = BUNDLES.map((b) => {
    const thumbs = b.productIds
      .map((pid) => PRODUCTS.find((p) => p.id === pid))
      .filter(Boolean)
      .map(
        (p) =>
          `<img class="bundle-thumb" src="${escapeHtml(u(p.image))}" alt="${escapeHtml(p.name[state.lang])}" width="42" height="42" loading="lazy" />`
      )
      .join('');

    return `
    <button type="button" class="bundle-card glow-card" data-open-bundle="${escapeHtml(b.id)}">
      <div class="bundle-thumbs-stack">${thumbs}</div>
      <div class="bundle-card-info">
        <div class="bundle-title-row">
          <h4 class="bundle-name">${escapeHtml(b.title[state.lang])}</h4>
          <span class="bundle-save-pill">${escapeHtml(s.shop.bundleSave)}</span>
        </div>
        <div class="bundle-price-row">
          <strong class="bundle-price-now tabular-num">${escapeHtml(formatPrice(b.price, s.meta.currency))}</strong>
          <span class="bundle-price-old tabular-num">${escapeHtml(formatPrice(b.originalPrice, s.meta.currency))}</span>
        </div>
      </div>
      <span class="bundle-chev" aria-hidden="true">›</span>
    </button>`;
  }).join('');
}

function updateFilterBadge() {
  let activeCount = 0;
  if (state.collection !== 'all') activeCount++;
  if (state.sort !== 'featured') activeCount++;
  if (state.inStockOnly) activeCount++;
  if (state.favoritesOnly) activeCount++;
  els.shopFilterBadge.textContent = String(activeCount);
  els.shopFilterBadge.hidden = activeCount === 0;
}

function renderShopFilters() {
  const s = t();
  const catNames = {
    all: s.shop.catAll,
    shampun: s.shop.catShampun,
    parfyum: s.shop.catParfyum,
    styling: s.shop.catStyling,
    saqal: s.shop.catSaqal,
  };

  els.categoryBar.innerHTML = SHOP_CATEGORIES.map((c) => {
    const count = c.id === 'all' ? PRODUCTS.length : PRODUCTS.filter((p) => p.category === c.id).length;
    return `
    <button
      type="button"
      class="cat-pill${state.category === c.id ? ' is-active' : ''}"
      data-category="${escapeHtml(c.id)}"
      aria-pressed="${state.category === c.id ? 'true' : 'false'}"
    >
      <span>${escapeHtml(categoryLabel('product', c.id, catNames[c.id]))}</span>
      <span class="cat-count tabular-num">${escapeHtml(count)}</span>
    </button>`;
  }).join('');

  updateFilterBadge();
}

function filteredProducts() {
  const q = state.searchQuery.trim().toLowerCase();
  let list = PRODUCTS.filter((p) => {
    if (state.favoritesOnly && !state.favorites.has(p.id)) return false;
    if (state.inStockOnly && !p.inStock) return false;
    if (state.collection !== 'all' && !p.collection.includes(state.collection)) return false;
    if (state.category !== 'all' && p.category !== state.category) return false;
    if (q) {
      const hay = `${p.name[state.lang]} ${p.description[state.lang]} ${p.notes[state.lang]}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (state.sort === 'price-asc') list = list.slice().sort((a, b) => a.price - b.price);
  else if (state.sort === 'price-desc') list = list.slice().sort((a, b) => b.price - a.price);
  return list;
}

function renderShopGrid() {
  const s = t();
  const list = filteredProducts();
  els.shopFoundCount.textContent = `${list.length} ${s.shop.foundSuffix}`;
  els.shopGrid.setAttribute('data-view', state.viewMode);
  els.shopEmpty.textContent = s.shop.empty;
  els.shopEmpty.hidden = list.length > 0;

  // Minimalist product cards: Image + Name + Price ONLY; clicking opens 3D Detail Modal
  els.shopGrid.innerHTML = list
    .map((p) => {
      const isFav = state.favorites.has(p.id);
      return `
      <article class="product-card glow-card${p.inStock ? '' : ' is-oos'}" data-open-product="${escapeHtml(p.id)}" tabindex="0" role="button" aria-label="${escapeHtml(p.name[state.lang])}">
        <div class="product-media-wrap">
          <div class="product-open-btn">
            <img src="${escapeHtml(u(p.image))}" alt="${escapeHtml(p.name[state.lang])}" width="300" height="300" loading="lazy" />
          </div>
          <div class="product-top-badges">
            <span class="badge-3d-tag">${escapeHtml(s.shop.badge3d)}</span>
            ${p.discountPct ? `<span class="discount-badge">−${escapeHtml(p.discountPct)}%</span>` : ''}
          </div>
          <button
            type="button"
            class="fav-heart-btn${isFav ? ' is-fav' : ''}"
            data-toggle-fav="${escapeHtml(p.id)}"
            data-stop-card
            aria-label="${escapeHtml(s.shop.favAria)}"
            aria-pressed="${isFav ? 'true' : 'false'}"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="${isFav ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M12 20.5s-7.5-4.8-9.2-9C1.6 8.3 3.8 5 7.2 5c2 0 3.6 1.1 4.8 2.7C13.2 6.1 14.8 5 16.8 5c3.4 0 5.6 3.3 4.4 6.5-1.7 4.2-9.2 9-9.2 9z" />
            </svg>
          </button>
        </div>

        <div class="product-body-min">
          <h3 class="product-title">${escapeHtml(p.name[state.lang])}</h3>
          <div class="product-price-line">
            <strong class="product-price tabular-num">${escapeHtml(formatPrice(p.price, s.meta.currency))}</strong>
            ${p.oldPrice ? `<span class="product-old-price tabular-num">${escapeHtml(formatPrice(p.oldPrice, s.meta.currency))}</span>` : ''}
          </div>
        </div>
      </article>`;
    })
    .join('');
}

function renderDelivery() {
  const s = t();
  els.deliveryTitle.textContent = s.delivery.title;
  els.deliveryGrid.innerHTML = s.delivery.steps
    .map(
      (st, idx) => `
    <article class="delivery-step-card glow-card">
      <div class="delivery-step-top">
        <span class="delivery-icon-orb">${DELIVERY_ICONS[idx % DELIVERY_ICONS.length]}</span>
        <span class="delivery-step-tag tabular-num">${escapeHtml(st.num)} · ${escapeHtml(st.tag)}</span>
      </div>
      <h3 class="delivery-step-title">${escapeHtml(st.title)}</h3>
      <p class="delivery-step-desc">${escapeHtml(st.desc)}</p>
    </article>`
    )
    .join('');
}

function renderCart() {
  const s = t();
  const totalQty = state.cart.reduce((sum, item) => sum + item.qty, 0);
  const sub = cartSubtotal();
  const threshold = SALON_INFO.freeDeliveryThreshold;

  els.cartCountBadges.forEach((b) => {
    b.textContent = String(totalQty);
  });

  const pct = Math.min(100, Math.round((sub / threshold) * 100));
  els.freeShipFill.style.width = `${pct}%`;
  if (sub >= threshold) {
    els.freeShipText.classList.add('is-unlocked');
    els.freeShipText.innerHTML = `<span>${escapeHtml(s.cart.freeShipUnlocked)}</span><span class="tabular-num">100%</span>`;
  } else {
    els.freeShipText.classList.remove('is-unlocked');
    const rem = formatPrice(threshold - sub, s.meta.currency);
    els.freeShipText.innerHTML = `<span>${escapeHtml(s.cart.freeShipRemaining)}</span><strong class="tabular-num">${escapeHtml(rem)}</strong>`;
  }

  els.cartEmpty.hidden = state.cart.length > 0;
  els.cartSubtotalValue.textContent = formatPrice(sub, s.meta.currency);
  els.cartCheckoutBtn.disabled = state.cart.length === 0;

  // owner's variant 4B: delivery turned off in the admin = the button stays, greyed, with a note under it
  const off = deliveryOff();
  if (off) state.deliveryMethod = 'pickup';
  els.freeShipBox.hidden = off;
  els.dmethodOffNotes.forEach((n) => {
    n.hidden = !off || (n.id === 'co-method-off-note' && state.checkoutMode !== 'order');
    n.textContent = off ? s.cart.deliveryOffNote : '';
  });
  els.dmethodBtns.forEach((b) => {
    const isDelivery = b.getAttribute('data-delivery-method') === 'delivery';
    b.disabled = off && isDelivery;
    b.classList.toggle('is-off', off && isDelivery);
    const active = b.getAttribute('data-delivery-method') === state.deliveryMethod;
    b.classList.toggle('is-active', active);
    b.setAttribute('aria-pressed', active ? 'true' : 'false');
  });

  els.cartItems.innerHTML = state.cart
    .map((entry) => {
      const info = getCartItemInfo(entry);
      if (!info) return '';
      return `
      <div class="cart-row">
        <img class="cart-row-img" src="${escapeHtml(u(info.image))}" alt="${escapeHtml(info.title)}" width="48" height="48" />
        <div class="cart-row-info">
          <strong>${escapeHtml(info.title)}</strong>
          <small>${escapeHtml(info.meta)}</small>
          <span class="tabular-num">${escapeHtml(formatPrice(info.price * entry.qty, s.meta.currency))}</span>
        </div>
        <div class="cart-row-qty">
          <button type="button" class="qty-mini-btn" data-cart-dec="${escapeHtml(entry.key)}" aria-label="−">−</button>
          <span class="tabular-num">${escapeHtml(entry.qty)}</span>
          <button type="button" class="qty-mini-btn" data-cart-inc="${escapeHtml(entry.key)}" aria-label="+">+</button>
        </div>
      </div>`;
    })
    .join('');

  if (state.cartRestored) writeCart(state.cart);
  if (state.checkoutOpen && state.checkoutView === 'form') renderCheckoutSummary();
  if (state.accountOpen) renderAccountModal();
}

function renderFavoritesUI() {
  const s = t();
  const count = state.favorites.size;
  els.favCountBadges.forEach((b) => {
    b.textContent = String(count);
    b.hidden = count === 0;
  });
  els.headerFavBtn.classList.toggle('is-active', state.favoritesOnly);
  updateFilterBadge();

  if (count === 0) {
    els.drawerFavList.innerHTML = `<p style="margin:0;font-size:12px;color:var(--muted)">${escapeHtml(s.drawer.favoritesEmpty)}</p>`;
  } else {
    const items = Array.from(state.favorites)
      .map((pid) => PRODUCTS.find((p) => p.id === pid))
      .filter(Boolean);
    els.drawerFavList.innerHTML = items
      .map(
        (p) => `
      <div class="drawer-fav-row">
        <span>${escapeHtml(p.name[state.lang])}</span>
        <button type="button" class="toast-action" data-quick-add-prod="${escapeHtml(p.id)}">+ ${escapeHtml(s.nav.cart)}</button>
      </div>`
      )
      .join('');
  }
  if (state.accountOpen) renderAccountModal();
}

/* ---------- Master Profile Modal ---------- */
function openMasterModal(masterId) {
  const m = MASTERS.find((x) => x.id === masterId);
  if (!m) return;
  state.masterModalId = masterId;
  renderMasterModal();
  if (masterReviews) masterReviews.open(masterId);
  els.masterModalBackdrop.hidden = false;
  els.masterModal.hidden = false;
  syncBodyLock();
}

function closeMasterModal() {
  state.masterModalId = null;
  els.masterModalBackdrop.hidden = true;
  els.masterModal.hidden = true;
  syncBodyLock();
}

// A master not connected in the Navbat bot yet: the button stays, says "Jaqında" and goes nowhere (owner, 2026-12-16).
function setBookLink(a, href, label, soonLabel) {
  a.textContent = href ? label : soonLabel;
  if (href) a.href = href;
  else a.removeAttribute('href');
  a.classList.toggle('is-soon', !href);
  a.classList.toggle('pill-cta-primary', Boolean(href));
  a.classList.toggle('pill-cta-ghost', !href);
  if (href) a.removeAttribute('aria-disabled');
  else a.setAttribute('aria-disabled', 'true');
}

function renderMasterModal() {
  if (!state.masterModalId) return;
  const m = MASTERS.find((x) => x.id === state.masterModalId);
  if (!m) return;
  const s = t();

  els.masterModalBadge.textContent = m.badgeType === 'ustaz' ? s.meta.ustazBadge : s.meta.sampleBadge;
  els.masterModalBadge.className = m.badgeType === 'ustaz' ? 'ustaz-badge' : 'sample-badge';
  els.masterModalRating.textContent = `★ ${m.rating}`;
  els.masterModalAva.className = m.badgeType === 'ustaz' ? 'master-modal-ava is-ustaz' : 'master-modal-ava';
  els.masterModalImg.src = u(m.avatar);
  els.masterModalImg.alt = m.name;
  els.masterModalName.textContent = m.name;
  els.masterModalRole.textContent = m.role[state.lang];
  els.masterModalHoursLabel.textContent = `${s.masters.modalSchedule}:`;
  els.masterModalHoursVal.textContent = `${s.meta.dailyLabel} · ${m.schedule}`;
  els.masterModalSpecs.innerHTML = (m.specialties[state.lang] || [])
    .map((sp) => `<span class="master-spec-tag">${escapeHtml(sp)}</span>`)
    .join('');

  els.masterModalBio.textContent = m.bio[state.lang];
  els.masterModalServicesHeading.textContent = s.masters.modalServices;
  els.masterModalWorksHeading.textContent = s.masters.modalWorks;
  setBookLink(els.masterModalBookBtn, u(m.bookingUrl), s.masters.modalBookCta, s.masters.soonBtn);

  const selId = state.selectedServices[m.id] || m.services[0].id;
  const selSvc = m.services.find((sv) => sv.id === selId) || m.services[0];
  els.masterModalSelName.textContent = `${selSvc.name[state.lang]} · ${selSvc.minutes} ${s.meta.minutesShort}`;
  els.masterModalSelPrice.textContent = formatPrice(selSvc.price, s.meta.currency);

  els.masterModalServices.innerHTML = m.services
    .map(
      (sv) => `
    <button type="button" class="mserv-btn${sv.id === selSvc.id ? ' is-active' : ''}" data-modal-master-svc="${escapeHtml(m.id + ':' + sv.id)}">
      <span>
        <span class="mserv-name">${escapeHtml(sv.name[state.lang])}</span>
        <span class="mserv-min tabular-num">${escapeHtml(sv.minutes)} ${escapeHtml(s.meta.minutesShort)}</span>
      </span>
      <strong class="mserv-price tabular-num">${escapeHtml(formatPrice(sv.price, s.meta.currency))}</strong>
    </button>`
    )
    .join('');

  const works = (m.workIds || [])
    .map((wid) => PORTFOLIO_WORKS.find((w) => w.id === wid))
    .filter(Boolean);

  els.masterModalWorks.innerHTML = works
    .map(
      (w) => `
    <button type="button" class="master-work-thumb" data-open-lightbox="${escapeHtml(w.id)}" aria-label="${escapeHtml(w.title[state.lang])}">
      <img src="${escapeHtml(u(w.image))}" alt="${escapeHtml(w.title[state.lang])}" loading="lazy" />
    </button>`
    )
    .join('');
}

/* ---------- Course Detail Modal ---------- */
function openCourseModal(courseId) {
  const c = COURSES.find((x) => x.id === courseId);
  if (!c) return;
  state.courseModalId = courseId;
  renderCourseModal();
  els.courseModalBackdrop.hidden = false;
  els.courseModal.hidden = false;
  syncBodyLock();
}

function closeCourseModal() {
  state.courseModalId = null;
  els.courseModalBackdrop.hidden = true;
  els.courseModal.hidden = true;
  syncBodyLock();
}

function renderCourseModal() {
  if (!state.courseModalId) return;
  const c = COURSES.find((x) => x.id === state.courseModalId);
  if (!c) return;
  const s = t();
  const mentor = MASTERS.find((m) => m.id === c.mentorId) || MASTERS[0];

  els.courseModalBadge.textContent = s.meta.sampleBadge;
  els.courseModalBadge.hidden = !c.sample;
  els.courseModalFormat.textContent = c.format[state.lang];
  els.courseModalTitle.textContent = c.title[state.lang];
  els.courseModalDesc.textContent = c.desc[state.lang];

  els.courseModalMentorImg.src = u(mentor.avatar);
  els.courseModalMentorName.textContent = mentor.name;
  els.courseModalMentorRole.textContent = s.courses.mentorRole;

  els.courseModalLessons.textContent = `${c.lessonsCount} ${s.courses.lessonsSuffix}`;
  els.courseModalDuration.textContent = c.duration[state.lang];
  els.courseModalCert.textContent = s.courses.certLabel;
  els.courseModalCert.hidden = !c.certificate;

  els.courseModalPrice.textContent = formatPrice(c.price, s.meta.currency);
  if (c.oldPrice) {
    els.courseModalOldPrice.textContent = formatPrice(c.oldPrice, s.meta.currency);
    els.courseModalOldPrice.hidden = false;
  } else {
    els.courseModalOldPrice.hidden = true;
  }

  els.courseModalProgramHeading.textContent = s.courses.programHeading;
  els.courseModalModules.innerHTML = (c.modules[state.lang] || [])
    .map((m) => `<li>${escapeHtml(m)}</li>`)
    .join('');

  els.courseModalAddBtn.textContent = s.courses.addCartBtn;
  els.courseModalBuyBtn.textContent = s.courses.buyNowBtn;
}

/* ---------- Bundle Detail Modal ---------- */
function openBundleModal(bundleId) {
  const b = BUNDLES.find((x) => x.id === bundleId);
  if (!b) return;
  state.bundleModalId = bundleId;
  renderBundleModal();
  els.bundleModalBackdrop.hidden = false;
  els.bundleModal.hidden = false;
  syncBodyLock();
}

function closeBundleModal() {
  state.bundleModalId = null;
  els.bundleModalBackdrop.hidden = true;
  els.bundleModal.hidden = true;
  syncBodyLock();
}

function renderBundleModal() {
  if (!state.bundleModalId) return;
  const b = BUNDLES.find((x) => x.id === state.bundleModalId);
  if (!b) return;
  const s = t();

  els.bundleModalBadge.textContent = s.meta.sampleBadge;
  els.bundleModalSave.textContent = s.shop.bundleSave;
  els.bundleModalTitle.textContent = b.title[state.lang];
  els.bundleModalDesc.textContent = b.subtitle[state.lang];
  els.bundleModalPrice.textContent = formatPrice(b.price, s.meta.currency);
  els.bundleModalOldPrice.textContent = formatPrice(b.originalPrice, s.meta.currency);
  els.bundleModalIncludesHeading.textContent = s.shop.bundleIncludes;
  els.bundleModalAddBtn.textContent = s.shop.addBtn;
  els.bundleModalOrderBtn.textContent = s.shop.orderBtn;
  els.bundleModalOrderBtn.href = u(SALON_INFO.shopUrl);

  const items = b.productIds.map((pid) => PRODUCTS.find((p) => p.id === pid)).filter(Boolean);
  els.bundleModalItems.innerHTML = items
    .map(
      (p) => `
    <div class="bundle-item-row">
      <img src="${escapeHtml(u(p.image))}" alt="${escapeHtml(p.name[state.lang])}" width="44" height="44" />
      <div class="bundle-item-meta">
        <strong>${escapeHtml(p.name[state.lang])}</strong>
        <small>${escapeHtml(p.volume)} · ${escapeHtml(p.notes[state.lang])}</small>
      </div>
    </div>`
    )
    .join('');
}

/* ---------- Portfolio Lightbox Modal ---------- */
function openLightbox(workId) {
  const w = PORTFOLIO_WORKS.find((x) => x.id === workId);
  if (!w) return;
  if (state.masterModalId) closeMasterModal();
  state.lightboxWorkId = workId;
  renderLightbox();
  els.lightboxBackdrop.hidden = false;
  els.lightboxModal.hidden = false;
  syncBodyLock();
}

function closeLightbox() {
  state.lightboxWorkId = null;
  els.lightboxBackdrop.hidden = true;
  els.lightboxModal.hidden = true;
  syncBodyLock();
}

function stepLightbox(dir) {
  const list = filteredWorks().length ? filteredWorks() : PORTFOLIO_WORKS;
  const idx = list.findIndex((w) => w.id === state.lightboxWorkId);
  const nextIdx = (idx + dir + list.length) % list.length;
  state.lightboxWorkId = list[nextIdx].id;
  renderLightbox();
}

function renderLightbox() {
  if (!state.lightboxWorkId) return;
  const w = PORTFOLIO_WORKS.find((x) => x.id === state.lightboxWorkId);
  if (!w) return;
  const s = t();
  const master = MASTERS.find((m) => m.id === w.masterId);
  const prod = PRODUCTS.find((p) => p.id === w.productId);

  els.lightboxBadge.textContent = s.meta.sampleBadge;
  els.lightboxBadge.hidden = !w.sample;
  els.lightboxMasterPill.textContent = master ? master.name : '';
  els.lightboxImg.src = u(w.image);
  els.lightboxImg.alt = w.title[state.lang];
  els.lightboxTitle.textContent = w.title[state.lang];
  els.lightboxDesc.textContent = w.desc[state.lang];
  els.lightboxBookBtn.textContent = s.works.bookThisStyle;
  els.lightboxBookBtn.href = u(master && master.bookingUrl) || u(SALON_INFO.bookingUrl);

  if (prod) {
    els.lightboxProductWrap.hidden = false;
    els.lightboxProdImg.src = u(prod.image);
    els.lightboxProdImg.alt = prod.name[state.lang];
    els.lightboxProdKicker.textContent = s.works.usedProduct;
    els.lightboxProdName.textContent = prod.name[state.lang];
    els.lightboxProdPrice.textContent = formatPrice(prod.price, s.meta.currency);
    els.lightboxProdAdd.textContent = s.works.addUsedProduct;
    els.lightboxProdAdd.setAttribute('data-quick-add-prod', prod.id);
  } else {
    els.lightboxProductWrap.hidden = true;
  }
}

/* ---------- True 3D Product Quick-View Modal ---------- */
function openProductModal(productId) {
  const p = PRODUCTS.find((x) => x.id === productId);
  if (!p) return;
  state.productModalId = productId;
  els.productModalBackdrop.hidden = false;
  els.productModal.hidden = false;
  syncBodyLock();

  els.modalAngleTabs.forEach((tab) => {
    tab.classList.toggle('is-active', tab.getAttribute('data-modal-angle') === 'front');
  });
  renderProductModal(); // shows the product photo until the 3D viewer is ready
  if (reviews) reviews.open(productId);

  if (!product3dViewer && !productHasMedia(PRODUCTS.find((x) => x.id === productId))) {
    loadProduct3DViewer().then((mod) => {
      if (!mod || product3dViewer || !state.productModalId) return;
      product3dViewer = mod.createProduct3DViewer(els.modalStage);
      renderProductModal();
      const activeTab = els.modalAngleTabs.find((x) => x.classList.contains('is-active'));
      if (product3dViewer && activeTab) product3dViewer.setAngle(activeTab.getAttribute('data-modal-angle'));
    });
  }
}

function productHasMedia(p) {
  return Boolean(p && ((p.spin && p.spin.base) || (p.gallery && p.gallery.length)));
}

function closeProductModal() {
  if (product3dViewer) product3dViewer.hide();
  if (productMedia) { productMedia.destroy(); productMedia = null; }
  state.productModalId = null;
  els.productModalBackdrop.hidden = true;
  els.productModal.hidden = true;
  syncBodyLock();
}

function renderProductModal() {
  if (!state.productModalId) return;
  const p = PRODUCTS.find((x) => x.id === state.productModalId);
  if (!p) return;
  const s = t();
  const catNames = {
    shampun: s.shop.catShampun,
    parfyum: s.shop.catParfyum,
    styling: s.shop.catStyling,
    saqal: s.shop.catSaqal,
  };

  els.productModalBadge.textContent = s.meta.sampleBadge;
  els.productModalBadge.hidden = !p.sample;
  els.modalStockPill.textContent = `• ${p.inStock ? s.meta.inStock : s.meta.outOfStock}`;

  if (productMedia) { productMedia.destroy(); productMedia = null; }
  const hasMedia = productHasMedia(p);
  els.productModal.querySelector('.modal-view-tabs').hidden = hasMedia;
  els.modalTiltHint.hidden = hasMedia;
  els.modalStage.classList.toggle('has-media', hasMedia);
  if (hasMedia) {
    if (product3dViewer) product3dViewer.hide();
    productMedia = productMediaView(els.modalStage, p, p.name[state.lang],
      { spin: s.shop.mediaSpin, photos: s.shop.mediaPhotos, hint: s.shop.spinHint }, u);
  } else if (product3dViewer) {
    product3dViewer.showProduct(p, state.lang);
  } else {
    els.modalStage.innerHTML = `<img src="${escapeHtml(u(p.image))}" alt="${escapeHtml(p.name[state.lang])}" style="width:100%;height:100%;object-fit:contain;padding:16px" />`;
  }

  els.productModalTitle.textContent = p.name[state.lang];
  els.modalProductDesc.textContent = p.description[state.lang];
  els.modalProductPrice.textContent = formatPrice(p.price, s.meta.currency);
  if (p.oldPrice) {
    els.modalProductOldPrice.textContent = formatPrice(p.oldPrice, s.meta.currency);
    els.modalProductOldPrice.hidden = false;
  } else {
    els.modalProductOldPrice.hidden = true;
  }

  els.specVolLabel.textContent = s.shop.specVol;
  els.modalProductVolume.textContent = p.volume;
  els.specCatLabel.textContent = s.shop.specCat;
  els.modalProductCat.textContent = categoryLabel('product', p.category, catNames[p.category]);
  els.specNotesLabel.textContent = s.shop.specNotes;
  els.modalProductNotes.textContent = p.notes[state.lang];
  els.specDelivLabel.textContent = s.shop.specDeliv;
  els.modalProductDeliv.textContent = s.meta.deliveryVal;

  els.modalAddCartBtn.textContent = s.shop.addBtn;
  els.modalAddCartBtn.disabled = !p.inStock;
  els.modalOrderLink.textContent = s.shop.orderBtn;
  els.modalOrderLink.href = u(SALON_INFO.shopUrl);
  els.modalFavBtn.classList.toggle('is-fav', state.favorites.has(p.id));
}

/* ---------- Drawers ---------- */
function openDrawer() {
  setLangDropdown(false);
  state.drawerOpen = true;
  els.drawerBackdrop.hidden = false;
  els.navDrawer.hidden = false;
  els.menuBtn.setAttribute('aria-expanded', 'true');
  syncBodyLock();
}

function closeDrawer() {
  state.drawerOpen = false;
  els.drawerBackdrop.hidden = true;
  els.navDrawer.hidden = true;
  els.menuBtn.setAttribute('aria-expanded', 'false');
  syncBodyLock();
}

function openCart() {
  setLangDropdown(false);
  // the open cart shows the item itself: drop "added to cart" toasts so they never sit over the drawer (0.2.2)
  if (els.toastStack) els.toastStack.replaceChildren();
  state.cartOpen = true;
  els.cartBackdrop.hidden = false;
  els.cartDrawer.hidden = false;
  els.cartBtn.setAttribute('aria-expanded', 'true');
  syncBodyLock();
}

function closeCart() {
  state.cartOpen = false;
  els.cartBackdrop.hidden = true;
  els.cartDrawer.hidden = true;
  els.cartBtn.setAttribute('aria-expanded', 'false');
  syncBodyLock();
}

/* ---------- Checkout / course sign-up sheet (stage 3, variant B) ---------- */
function restoreCart() {
  if (state.cartRestored) return;
  const { kept, dropped } = keepKnown(readCart(), { products: PRODUCTS, bundles: BUNDLES });
  const merged = kept.map((e) => ({ key: `${e.kind}:${e.id}`, ...e }));
  state.cart.forEach((e) => {
    if (!merged.some((m) => m.key === e.key)) merged.push(e);
  });
  state.cart = merged;
  state.cartRestored = true;
  renderCart();
  if (dropped.length) showToast(t().checkout.errors.cartDropped);
}

function refreshCatalog() {
  loadCatalog()
    .then(({ data, source }) => {
      applyCatalog(data);
      els.html.dataset.catalogSource = source;
      renderCatalogSections();
    })
    .catch(() => {});
}

function deliveryOff() {
  return Boolean(state.siteConfig && state.siteConfig.deliveryEnabled === false);
}

function loadSiteConfig() {
  if (state.siteConfig) return;
  getJson('/api/site-config').then((config) => {
    if (!config || typeof config !== 'object') return;
    state.siteConfig = config;
    renderCart();
    if (state.checkoutOpen) {
      renderCheckoutSummary();
      renderSubmitButton();
    }
  });
}

const CHECKOUT_FIELDS = {
  name: () => [els.coName, 'co-name-err'],
  phone: () => [els.coPhone, 'co-phone-err'],
  address: () => [els.coAddress, 'co-address-err'],
  comment: () => [els.coComment, 'co-comment-err'],
  consent: () => [els.coConsent, 'co-consent-err'],
};

function placeSheet() {
  const vv = window.visualViewport;
  if (!vv) return;
  // the sheet follows the on-screen keyboard so the submit button stays visible
  const hidden = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
  els.checkoutSheet.style.bottom = `${hidden}px`;
  els.checkoutSheet.style.top = `${vv.offsetTop + (hidden > 0 ? 8 : 28)}px`;
}

function followKeyboard(on) {
  const vv = window.visualViewport;
  if (!vv) return;
  const method = on ? 'addEventListener' : 'removeEventListener';
  vv[method]('resize', placeSheet);
  vv[method]('scroll', placeSheet);
  if (on) placeSheet();
  else {
    els.checkoutSheet.style.top = '';
    els.checkoutSheet.style.bottom = '';
  }
}

function openCheckout(mode, courseId = null) {
  if (mode === 'order' && state.cart.length === 0) return;
  if (state.cartOpen) closeCart();
  if (els.toastStack) els.toastStack.replaceChildren();
  state.checkoutOpen = true;
  state.checkoutMode = mode;
  state.checkoutView = 'form';
  state.leadCourseId = courseId;
  clearAllErrors();
  renderCheckout();
  els.checkoutBackdrop.hidden = false;
  els.checkoutSheet.hidden = false;
  els.checkoutSheet.setAttribute('tabindex', '-1');
  els.checkoutSheet.focus({ preventScroll: true });
  syncBodyLock();
  followKeyboard(true);
  loadSiteConfig();
  prefillCheckout();
}

function closeCheckout() {
  state.checkoutOpen = false;
  state.checkoutView = 'form';
  els.checkoutBackdrop.hidden = true;
  els.checkoutSheet.hidden = true;
  followKeyboard(false);
  syncBodyLock();
}

function renderCheckout() {
  const s = t();
  const c = s.checkout;
  const lead = state.checkoutMode === 'lead';
  const thanks = state.checkoutView === 'thanks';
  const pay = state.checkoutView === 'pay';
  els.checkoutTitle.textContent = lead ? c.leadTitle : pay ? c.payTitle : c.title;
  els.checkoutBack.setAttribute('aria-label', lead ? c.leadBack : pay ? c.payBack : c.back);
  els.checkoutBack.hidden = thanks;
  els.checkoutClose.setAttribute('aria-label', c.close);
  els.checkoutForm.hidden = thanks || pay;
  els.checkoutPay.hidden = !pay;
  els.checkoutFoot.hidden = thanks;
  els.checkoutThanks.hidden = !thanks;

  const course = lead ? COURSES.find((x) => x.id === state.leadCourseId) : null;
  els.checkoutCourse.hidden = !course;
  els.checkoutCourse.textContent = course ? course.title[state.lang] : '';
  els.coNameLabel.textContent = c.name;
  els.coPhoneLabel.textContent = c.phone;
  els.coAddressLabel.textContent = c.address;
  els.coAddress.placeholder = c.addressPh;
  els.coCommentLabel.textContent = c.comment;
  els.coConsentText.textContent = c.consent;
  els.coPolicyLink.textContent = c.policy;
  els.coPolicyLink.href = `./maxfiylik.html?lang=${state.lang}`;
  els.coMethodGroup.hidden = lead;
  els.coSummary.hidden = lead;
  els.coMethodGroup.querySelectorAll('[data-delivery-method]').forEach((b) => {
    b.textContent = b.getAttribute('data-delivery-method') === 'pickup' ? s.cart.methodPickup : s.cart.methodDelivery;
  });
  renderSubmitButton();
  renderCheckoutSummary();
  if (pay) renderPay();
  if (thanks) renderThanks();
}

/* ---------- Card transfer step (stage 5b, owner's variant C) ---------- */
function cardForOrder() {
  return state.checkoutMode === 'order' ? payCard(state.siteConfig) : null;
}

function renderPay() {
  const s = t();
  const c = s.checkout;
  const card = cardForOrder();
  const useCard = Boolean(card) && state.payMethod === 'card';
  const sub = cartSubtotal();
  const fee = previewFee(sub, state.deliveryMethod, state.siteConfig);
  const sum = formatPrice(sub + (fee || 0), s.meta.currency);
  els.payStep.textContent = c.payStep;
  els.payAmountLabel.textContent = c.payAmount;
  els.payAmount.textContent = sum;
  els.payFeeNote.hidden = fee !== null;
  els.payFeeNote.textContent = c.payFeeExtra;
  els.payCardBlock.hidden = !useCard;
  els.payCashText.hidden = useCard;
  els.payCashText.textContent = c.pay;
  if (card) {
    els.payCardNumber.textContent = card.number;
    els.payHolder.textContent = card.holder ? c.holder.replace('{name}', card.holder) : '';
    els.payHolder.hidden = !card.holder;
  }
  els.payCopy.textContent = c.copy;
  els.payStep1.textContent = c.step1;
  els.payStep2.textContent = c.step2.replace('{sum}', sum);
  els.payStep3.textContent = c.step3;
  els.payUploadLabel.textContent = c.receiptAdd;
  els.payUploadHint.textContent = c.receiptHint;
  els.payOkLabel.textContent = c.receiptOk;
  els.payChange.textContent = c.receiptChange;
  const has = Boolean(state.receipt);
  els.payUpload.hidden = has;
  els.payPreview.hidden = !has;
  els.payFileName.textContent = has ? state.receipt.name : '';
  els.paySwitchAsk.textContent = useCard ? c.cashAsk : c.cardAsk;
  els.paySwitch.textContent = useCard ? c.cashLink : c.cardLink;
  els.paySwitch.parentElement.hidden = !card;
}

function showReceiptError(code) {
  const e = t().checkout.errors;
  els.payReceiptErr.textContent =
    code === 'required' ? e.receiptRequired : code === 'size' ? e.receiptSize : code === 'type' ? e.receiptType : e.receiptBad;
  els.payReceiptErr.hidden = false;
  els.payUpload.setAttribute('aria-invalid', 'true');
  els.payReceiptErr.scrollIntoView({ block: 'nearest' });
}

function clearPayErrors() {
  els.payReceiptErr.hidden = true;
  els.payReceiptErr.textContent = '';
  els.payUpload.removeAttribute('aria-invalid');
  els.payFormError.hidden = true;
  els.payFormErrorText.textContent = '';
}

async function pickReceipt(file) {
  clearPayErrors();
  els.payFile.value = ''; // the same picture can be picked again
  if (!file) return;
  const problem = receiptProblem(file);
  if (problem) {
    showReceiptError(problem);
    return;
  }
  const read = await readReceipt(file);
  if (!read) {
    showReceiptError('format');
    return;
  }
  state.receiptSeq += 1;
  state.receipt = { ...read, name: file.name || 'chek', id: state.receiptSeq };
  renderPay();
}

function copyCardNumber() {
  const card = cardForOrder();
  if (!card) return;
  const done = () => {
    els.payCopy.textContent = t().checkout.copied;
    setTimeout(() => {
      if (state.checkoutView === 'pay') els.payCopy.textContent = t().checkout.copy;
    }, 2000);
  };
  const digits = card.number.replace(/\D/g, '');
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(digits).then(done, () => {});
}

function renderSubmitButton() {
  const c = t().checkout;
  els.checkoutSubmit.disabled = state.sending;
  const toPay = state.checkoutView === 'form' && Boolean(cardForOrder());
  els.checkoutSubmit.textContent = state.sending
    ? c.sending
    : state.checkoutMode === 'lead'
      ? c.leadSubmit
      : toPay
        ? c.toPay
        : c.submit;
}

function renderCheckoutSummary() {
  const s = t();
  const c = s.checkout;
  const lead = state.checkoutMode === 'lead';
  els.coAddressField.hidden = lead || state.deliveryMethod !== 'delivery';
  if (lead) return;
  const sub = cartSubtotal();
  els.coPrelimLabel.textContent = c.prelim;
  els.coPrelimValue.textContent = formatPrice(sub, s.meta.currency);
  els.coFeeLabel.textContent = c.fee;
  const fee = previewFee(sub, state.deliveryMethod, state.siteConfig);
  // free delivery is once per customer: the server knows the phone's history, the page only says "first order"
  els.coFeeValue.textContent =
    fee === null ? c.feeAgreed : fee === 0 && state.deliveryMethod === 'delivery' ? c.feeFreeFirst : formatPrice(fee, s.meta.currency);
  els.coNote.textContent = c.note;
}

function readCheckoutForm() {
  return {
    name: els.coName.value,
    phone: els.coPhone.value,
    method: state.deliveryMethod,
    address: els.coAddress.value,
    comment: els.coComment.value,
    consent: els.coConsent.checked,
  };
}

function errorText(field, code) {
  const e = t().checkout.errors;
  if (code === 'required') return e.required;
  if (code === 'consent') return e.consent;
  if (code === 'length') return e.length;
  if (field === 'phone') return e.phoneFormat;
  if (field === 'name') return e.nameFormat;
  return e.format;
}

function clearFieldError(input) {
  input.removeAttribute('aria-invalid');
  const errId = input.getAttribute('aria-describedby');
  const errEl = errId ? document.getElementById(errId) : null;
  if (errEl) errEl.hidden = true;
}

function clearAllErrors() {
  Object.values(CHECKOUT_FIELDS).forEach((get) => clearFieldError(get()[0]));
  els.coFormError.hidden = true;
  els.coFormErrorText.textContent = '';
  els.coErrorCart.hidden = true;
}

function showFormError(message, withCartButton = false) {
  if (state.checkoutView === 'pay' && !withCartButton) {
    els.payFormErrorText.textContent = message;
    els.payFormError.hidden = false;
    els.payFormError.scrollIntoView({ block: 'nearest' });
    return;
  }
  if (state.checkoutView === 'pay') {
    state.checkoutView = 'form'; // stock problems are fixed in the cart (owner's 5A)
    renderCheckout();
  }
  els.coFormErrorText.textContent = message;
  // stock problems: the customer fixes them in the cart (owner's variant 5A)
  els.coErrorCart.textContent = t().checkout.back;
  els.coErrorCart.hidden = !withCartButton;
  els.coFormError.hidden = false;
  els.coFormError.scrollIntoView({ block: 'nearest' });
}

function showFieldErrors(errors) {
  let first = null;
  Object.entries(errors).forEach(([field, code]) => {
    const get = CHECKOUT_FIELDS[field];
    if (!get) return;
    const [input, errId] = get();
    const errEl = document.getElementById(errId);
    input.setAttribute('aria-invalid', 'true');
    errEl.textContent = errorText(field, code);
    errEl.hidden = false;
    if (!first) first = input;
  });
  if (first) {
    first.scrollIntoView({ block: 'center' });
    first.focus({ preventScroll: true });
  }
  return Boolean(first);
}

async function submitCheckout() {
  if (state.sending) return;
  const lead = state.checkoutMode === 'lead';
  const values = readCheckoutForm();
  clearAllErrors();
  clearPayErrors();
  const errors = validateForm(values, lead ? 'lead' : 'order');
  if (Object.keys(errors).length) {
    if (state.checkoutView === 'pay') {
      state.checkoutView = 'form';
      renderCheckout();
    }
    showFieldErrors(errors);
    return;
  }
  const card = cardForOrder();
  if (card && state.checkoutView === 'form') {
    // owner's variant C: the card and the receipt are a second step
    state.checkoutView = 'pay';
    renderCheckout();
    els.checkoutPay.scrollTop = 0;
    els.checkoutSheet.focus({ preventScroll: true });
    return;
  }
  const useCard = Boolean(card) && state.checkoutView === 'pay' && state.payMethod === 'card';
  if (useCard && !state.receipt) {
    showReceiptError('required');
    return;
  }
  const keeper = orderKeysFor(lead ? 'lead' : 'order');
  const content = lead
    ? leadBody(state.leadCourseId, values, state.lang, '')
    : orderBody(state.cart, values, state.lang, '');
  if (useCard) content.payment = 'card_transfer';
  // the key follows the picked picture (its number), not the megabytes of the picture itself
  const keyContent = useCard ? { ...content, receipt: state.receipt.id } : content;
  const body = { ...content, idempotencyKey: keeper.keyFor(keyContent) };
  if (useCard) body.receipt = { type: state.receipt.type, data: state.receipt.data };

  state.sending = true;
  renderSubmitButton();
  const res = await postJson(lead ? '/api/course-applications' : '/api/orders', body);
  state.sending = false;
  renderSubmitButton();
  handleCheckoutResult(res, keeper);
}

function orderKeysFor(mode) {
  return mode === 'lead' ? leadKeys : orderKeys;
}

function handleCheckoutResult(res, keeper) {
  const s = t();
  const e = s.checkout.errors;
  const data = res.data || {};
  if (res.ok) {
    keeper.reset();
    if (state.checkoutMode === 'order') {
      saveToken(data.number, data.viewToken);
      state.lastResult = { kind: 'order', order: data, token: data.viewToken, followUrl: data.followUrl || null };
      state.cart = [];
      renderCart();
    } else {
      state.lastResult = { kind: 'lead' };
    }
    els.checkoutForm.reset();
    state.receipt = null;
    state.payMethod = 'card';
    state.checkoutView = 'thanks';
    renderCheckout();
    els.thanksTitle.focus({ preventScroll: true });
    return;
  }
  if (res.status === 0) {
    showFormError(e.network); // same key on the next tap: the server makes one order at most
    return;
  }
  if (res.status === 422 && data.error === 'validation') {
    const fields = data.fields || {};
    if (fields.payment === 'unavailable') {
      // the owner turned the card off meanwhile: cash only from now on
      if (state.siteConfig) state.siteConfig = { ...state.siteConfig, card: null };
      renderCheckout();
      showFormError(e.cardOff);
    } else if (fields.receipt) {
      if (state.checkoutView !== 'pay') {
        state.checkoutView = 'pay';
        renderCheckout();
      }
      showReceiptError(fields.receipt);
    } else if (fields.delivery === 'unavailable') {
      // the owner turned delivery off meanwhile: pickup only from now on (variant 4B)
      state.siteConfig = { ...(state.siteConfig || {}), deliveryEnabled: false };
      renderCart();
      renderCheckout();
      showFormError(e.deliveryOff);
    }
    else if (!showFieldErrors(fields)) showFormError(e.generic);
    return;
  }
  if (res.status === 422 && data.error === 'item_unavailable' && state.checkoutMode === 'order') {
    const gone = new Set(data.items || []);
    state.cart = state.cart.filter((x) => !gone.has(x.id));
    renderCart();
    showFormError(e.unavailable, true);
    refreshCatalog();
    if (state.cart.length === 0) els.checkoutSubmit.disabled = true;
    return;
  }
  if (res.status === 409 && data.error === 'out_of_stock') {
    const names = state.cart
      .filter((x) => (data.items || []).includes(x.id))
      .map((x) => (getCartItemInfo(x) || { title: x.id }).title);
    showFormError(e.outOfStock.replace('{items}', names.join(', ')), true);
    refreshCatalog();
    return;
  }
  if (res.status === 429) {
    const minutes = Math.max(1, Math.ceil((Number(data.retryAfter) || 60) / 60));
    showFormError(e.rateLimited.replace('{m}', String(minutes)));
    return;
  }
  if (res.status === 409 && data.error === 'idempotency_conflict') keeper.reset();
  showFormError(e.generic);
}

function renderThanks() {
  const s = t();
  const c = s.checkout;
  const result = state.lastResult || { kind: 'lead' };
  const isOrder = result.kind === 'order';
  els.thanksTitle.textContent = isOrder ? c.thanksTitle : c.leadThanks;
  els.thanksNumberBlock.hidden = !isOrder;
  els.thanksSummary.hidden = !isOrder;
  els.thanksContact.textContent = !isOrder
    ? c.leadContact
    : result.order.deliveryMethod === 'delivery'
      ? c.contactDelivery
      : c.contactPickup.replace('{hours}', s.drawer.hoursValue);
  els.thanksShop.textContent = c.shop;
  els.thanksView.hidden = !(isOrder && result.token);
  // owner's variant C (2026-12-15): when the sales bot is on, "follow in Telegram" is the main button
  const followUrl = isOrder && result.followUrl ? u(result.followUrl) : '';
  els.thanksFollow.hidden = !followUrl;
  els.thanksFollow.href = followUrl || './';
  els.thanksFollowLabel.textContent = c.follow;
  els.thanksView.classList.toggle('pill-cta-primary', !followUrl);
  els.thanksView.classList.toggle('pill-cta-ghost', Boolean(followUrl));
  if (!isOrder) return;
  const o = result.order;
  els.thanksNumberLabel.textContent = c.number;
  els.thanksNumber.textContent = o.number;
  const lines = (o.items || []).map(
    (item) =>
      `<div><span>${escapeHtml((item.title && (item.title[state.lang] || item.title.qq)) || item.id || '')} × ${escapeHtml(item.qty)}</span><strong class="tabular-num">${escapeHtml(formatPrice(item.lineTotal, s.meta.currency))}</strong></div>`
  );
  if (o.deliveryMethod === 'delivery') {
    const feeText = o.deliveryFee
      ? formatPrice(o.deliveryFee, s.meta.currency)
      : o.freeDelivery
        ? c.feeFree
        : c.feeAgreed; // 0 and not free: the owner has not set the fee yet
    lines.push(`<div><span>${escapeHtml(c.fee)}</span><span>${escapeHtml(feeText)}</span></div>`);
  }
  lines.push(
    `<div><b>${escapeHtml(c.total)}</b><strong class="tabular-num">${escapeHtml(formatPrice(o.total, s.meta.currency))}</strong></div>`,
    `<small>${escapeHtml(o.paymentMethod === 'card_transfer' ? c.payCard : c.pay)}</small>`
  );
  els.thanksSummary.innerHTML = lines.join('');
  if (result.token) {
    els.thanksView.textContent = c.view;
    els.thanksView.href = u(orderLink(o.number, result.token));
  }
}

function openOrderFromLink(params) {
  const number = params.get('order');
  const token = params.get('t');
  if (!number || !token) return;
  // the token leaves the address bar at once (history, screenshots, analytics)
  params.delete('order');
  params.delete('t');
  const rest = params.toString();
  window.history.replaceState(null, '', window.location.pathname + (rest ? `?${rest}` : '') + window.location.hash);
  getJson(`/api/orders/${encodeURIComponent(number)}?t=${encodeURIComponent(token)}`).then((order) => {
    if (!order || !order.number) {
      showToast(t().checkout.errors.generic);
      return;
    }
    state.lastResult = { kind: 'order', order, token: null };
    state.checkoutMode = 'order';
    state.checkoutOpen = true;
    state.checkoutView = 'thanks';
    renderCheckout();
    els.checkoutBackdrop.hidden = false;
    els.checkoutSheet.hidden = false;
    syncBodyLock();
  });
}

/* ---------- Full Language Sync ---------- */
function applyLanguage() {
  const s = t();
  els.html.lang = HTML_LANG[state.lang] || 'kaa';
  els.langCurrentCode.textContent = s.meta.langCode;

  els.allLangBtns.forEach((b) => {
    const active = b.getAttribute('data-lang-btn') === state.lang;
    b.classList.toggle('is-active', active);
    if (b.hasAttribute('aria-selected')) b.setAttribute('aria-selected', active ? 'true' : 'false');
    if (b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed', active ? 'true' : 'false');
  });

  // Header & Nav
  els.navLinkWhy.textContent = s.nav.whyUs;
  els.navLinkMasters.textContent = s.nav.masters;
  if (els.navLinkCourses) els.navLinkCourses.textContent = s.nav.courses;
  els.navLinkWorks.textContent = s.nav.works;
  els.navLinkShop.textContent = s.nav.shop;
  els.navLinkDelivery.textContent = s.nav.delivery;
  els.navCartLabel.textContent = s.nav.cart;
  els.menuBtn.setAttribute('aria-label', s.nav.menuAria);
  els.headerFavBtn.setAttribute('aria-label', s.nav.favAria);
  els.langDropdownBtn.setAttribute('aria-label', s.nav.langAria);
  renderAccountHeaderUI();

  // Hero
  if (els.heroAtelierTag) els.heroAtelierTag.textContent = s.hero.atelierTag;
  els.heroTitleLine1.textContent = s.hero.titleLine1;
  els.heroTitleHighlight.textContent = s.hero.titleHighlight;
  els.heroSubtitle.textContent = s.hero.subtitle;
  els.heroSearchInput.placeholder = s.hero.searchPlaceholder;
  els.heroSearchSubmit.setAttribute('aria-label', s.hero.searchSubmitAria);
  els.heroBookLabel.textContent = s.hero.bookCta;
  els.heroShopLabel.textContent = s.hero.shopCta;
  if (els.heroTrustExp) els.heroTrustExp.textContent = s.hero.trustExp;
  if (els.heroTrustHours) els.heroTrustHours.textContent = s.hero.trustHours;

  // Shop headers & filter controls
  els.shopTitle.textContent = s.shop.title;
  els.shopSubtitle.textContent = s.shop.subtitle;
  els.shopSearch.placeholder = s.shop.searchPlaceholder;
  els.shopFilterBtnLabel.textContent = s.shop.filterBtn;
  els.shopFilterReset.textContent = s.shop.filterReset;
  els.optSortFeatured.textContent = s.shop.sortFeatured;
  els.optSortLow.textContent = s.shop.sortLow;
  els.optSortHigh.textContent = s.shop.sortHigh;
  els.viewGridLabel.textContent = s.shop.viewGrid;
  els.viewListLabel.textContent = s.shop.viewList;
  els.colAllBtn.textContent = s.shop.colAll;
  els.colFeaturedBtn.textContent = s.shop.colFeatured;
  els.colSaleBtn.textContent = s.shop.colSale;
  els.colNewBtn.textContent = s.shop.colNew;
  els.stockToggleLabel.textContent = s.shop.inStockOnly;
  els.tabFront.textContent = s.shop.tabFront;
  els.tabBack.textContent = s.shop.tabBack;
  els.tabSpin.textContent = s.shop.tabSpin;
  els.modalTiltHint.textContent = s.shop.modalHint;

  // Footer & Bottom Bar
  els.footerTagline.textContent = s.footer.tagline;
  els.footerNavTitle.textContent = s.footer.navTitle;
  els.footerSalonTitle.textContent = s.footer.salonTitle;
  els.footerConnectTitle.textContent = s.footer.connectTitle;
  els.flinkWhy.textContent = s.nav.whyUs;
  els.flinkMasters.textContent = s.nav.masters;
  if (els.flinkCourses) els.flinkCourses.textContent = s.nav.courses;
  els.flinkWorks.textContent = s.nav.works;
  els.flinkShop.textContent = s.nav.shop;
  els.flinkDelivery.textContent = s.nav.delivery;
  els.footerAddress.textContent = s.footer.address;
  els.footerHours.textContent = s.footer.hours;
  els.footerCtaLabel.textContent = s.footer.cta;
  els.footerCopyright.textContent = s.footer.copyright;
  els.footerOffer.textContent = s.footer.offer;
  els.footerOffer.href = `./oferta.html?lang=${state.lang}`;
  els.footerPrivacy.textContent = s.footer.privacy;
  els.footerPrivacy.href = `./maxfiylik.html?lang=${state.lang}`;

  els.btabHome.textContent = s.bottomBar.home;
  els.btabMasters.textContent = s.bottomBar.masters;
  els.btabBook.textContent = s.bottomBar.book;
  els.btabWorks.textContent = s.bottomBar.works;
  els.btabShop.textContent = s.bottomBar.shop;

  // Compact Nav Drawer
  els.drawerTitle.textContent = s.drawer.title;
  els.dnavWhy.textContent = s.nav.whyUs;
  els.dnavMasters.textContent = s.nav.masters;
  if (els.dnavCourses) els.dnavCourses.textContent = s.nav.courses;
  els.dnavWorks.textContent = s.nav.works;
  els.dnavShop.textContent = s.nav.shop;
  els.dnavDelivery.textContent = s.nav.delivery;
  els.drawerLangLabel.textContent = s.drawer.languageLabel;
  els.drawerFavHeading.textContent = s.drawer.favoritesBtn;
  els.drawerAddressValue.textContent = s.drawer.addressValue;
  els.drawerHoursValue.textContent = s.drawer.hoursValue;

  // Cart
  els.cartTitle.textContent = s.cart.title;
  els.cartEmptyTitle.textContent = s.cart.emptyTitle;
  els.cartEmptyDesc.textContent = s.cart.emptyDesc;
  els.dmethodPickup.textContent = s.cart.methodPickup;
  els.dmethodDelivery.textContent = s.cart.methodDelivery;
  els.cartSubtotalLabel.textContent = s.cart.subtotalLabel;
  els.cartCheckoutBtn.textContent = s.cart.checkoutBtn;
  els.cartCheckoutNote.textContent = s.cart.checkoutNote;

  renderWhyUs();
  renderDelivery();
  renderCatalogSections();
  if (state.checkoutOpen) renderCheckout();
}

// Everything drawn from catalog data. Before the catalog arrives these sections stay as they are in the HTML
// (no empty-state flash); boot() calls this again once it has the data.
function renderCatalogSections() {
  if (!catalogReady) return;
  renderHighlights();
  renderMasters();
  renderCourses();
  renderWorks();
  renderBundles();
  renderShopFilters();
  renderShopGrid();
  renderCart();
  renderFavoritesUI();
  if (state.accountOpen) renderAccountModal();
  if (state.masterModalId) renderMasterModal();
  if (state.courseModalId) renderCourseModal();
  if (state.bundleModalId) renderBundleModal();
  if (state.lightboxWorkId) renderLightbox();
  if (state.productModalId) renderProductModal();
  if (reviews) reviews.render();
  if (masterReviews) masterReviews.render();
  if (clipperController) clipperController.refresh();
}

/* ---------- Events ---------- */
function wireEvents() {
  // Language Dropdown Toggle
  els.langDropdownBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    setLangDropdown(!state.langDropdownOpen);
  });

  document.addEventListener('click', (e) => {
    if (state.langDropdownOpen && !els.langDropdown.contains(e.target)) {
      setLangDropdown(false);
    }
  });

  // Language buttons (dropdown, drawer, footer)
  els.allLangBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.getAttribute('data-lang-btn');
      if (LANGS.includes(next)) {
        state.lang = next;
        setLangDropdown(false);
        applyLanguage();
      }
    });
  });

  // Hero search
  els.heroSearchForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const q = els.heroSearchInput.value.trim();
    if (!q) return;
    const ql = q.toLowerCase();
    const masterHit = MASTERS.find((m) => m.name.toLowerCase().includes(ql));
    if (masterHit) {
      openMasterModal(masterHit.id);
      return;
    }
    const courseHit = COURSES.find((c) => c.title[state.lang].toLowerCase().includes(ql) || ql.includes('kurs') || ql.includes('dars') || ql.includes('курс'));
    if (courseHit) {
      document.getElementById('courses').scrollIntoView({ behavior: state.reducedMotion ? 'auto' : 'smooth' });
      return;
    }
    state.searchQuery = q;
    els.shopSearch.value = q;
    renderShopGrid();
    document.getElementById('shop').scrollIntoView({ behavior: state.reducedMotion ? 'auto' : 'smooth' });
  });

  // Nav Drawer
  els.menuBtn.addEventListener('click', openDrawer);
  els.drawerCloseBtn.addEventListener('click', closeDrawer);
  els.drawerBackdrop.addEventListener('click', closeDrawer);
  document.querySelectorAll('[data-drawer-jump]').forEach((a) => a.addEventListener('click', closeDrawer));
  els.drawerAccountBtn.addEventListener('click', openAccountModal);

  // Account Modal & Forms
  els.headerAccountBtn.addEventListener('click', openAccountModal);
  els.accountModalClose.addEventListener('click', closeAccountModal);
  els.accountModalBackdrop.addEventListener('click', closeAccountModal);

  // Header Favorites quick filter
  els.headerFavBtn.addEventListener('click', () => {
    state.favoritesOnly = !state.favoritesOnly;
    renderFavoritesUI();
    renderShopGrid();
    if (state.favoritesOnly) {
      document.getElementById('shop').scrollIntoView({ behavior: state.reducedMotion ? 'auto' : 'smooth' });
    }
  });

  // Cart Drawer
  els.cartBtn.addEventListener('click', () => { loadSiteConfig(); openCart(); });
  els.cartCloseBtn.addEventListener('click', closeCart);
  els.cartBackdrop.addEventListener('click', closeCart);
  els.dmethodBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      state.deliveryMethod = btn.getAttribute('data-delivery-method');
      renderCart();
    });
  });
  els.cartCheckoutBtn.addEventListener('click', () => openCheckout('order'));
  els.checkoutClose.addEventListener('click', closeCheckout);
  els.coErrorCart.addEventListener('click', () => {
    closeCheckout();
    openCart();
  });
  // on the thanks view a stray tap must not close it: the order number would be lost (no login yet)
  els.checkoutBackdrop.addEventListener('click', () => {
    if (state.checkoutView !== 'thanks') closeCheckout();
  });
  els.checkoutBack.addEventListener('click', () => {
    if (state.checkoutView === 'pay') {
      state.checkoutView = 'form';
      clearPayErrors();
      renderCheckout();
      return;
    }
    const mode = state.checkoutMode;
    closeCheckout();
    if (mode === 'order') openCart();
    else if (state.leadCourseId) openCourseModal(state.leadCourseId);
  });
  els.payUpload.addEventListener('click', () => els.payFile.click());
  els.payChange.addEventListener('click', () => els.payFile.click());
  els.payFile.addEventListener('change', () => pickReceipt(els.payFile.files && els.payFile.files[0]));
  els.payCopy.addEventListener('click', copyCardNumber);
  els.paySwitch.addEventListener('click', () => {
    state.payMethod = state.payMethod === 'card' ? 'cash' : 'card';
    clearPayErrors();
    renderPay();
  });
  els.checkoutForm.addEventListener('submit', (e) => {
    e.preventDefault();
    submitCheckout();
  });
  els.thanksShop.addEventListener('click', () => {
    closeCheckout();
    document.getElementById('shop').scrollIntoView({ behavior: state.reducedMotion ? 'auto' : 'smooth' });
  });
  [els.coName, els.coPhone, els.coAddress, els.coComment, els.coConsent].forEach((input) => {
    input.addEventListener('input', () => clearFieldError(input));
  });

  // Master Modal
  els.masterModalClose.addEventListener('click', closeMasterModal);
  els.masterModalBackdrop.addEventListener('click', closeMasterModal);

  // Course Detail Modal
  if (els.courseModalClose) els.courseModalClose.addEventListener('click', closeCourseModal);
  if (els.courseModalBackdrop) els.courseModalBackdrop.addEventListener('click', closeCourseModal);
  if (els.courseModalAddBtn) {
    els.courseModalAddBtn.addEventListener('click', () => {
      if (state.courseModalId) {
        const courseId = state.courseModalId;
        closeCourseModal();
        openCheckout('lead', courseId);
      }
    });
  }
  if (els.courseModalBuyBtn) {
    els.courseModalBuyBtn.addEventListener('click', () => {
      if (!state.courseModalId) return;
      const c = COURSES.find((x) => x.id === state.courseModalId);
      if (!c) return;
      const s = t();
      const msg = [
        `Jaxa Barber — ${s.courses.title}:`,
        `${c.title[state.lang]} (${c.format[state.lang]}, ${c.lessonsCount} ${s.courses.lessonsSuffix})`,
        `${formatPrice(c.price, s.meta.currency)}`,
          ].join('\n');
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(msg).catch(() => {});
      }
      showToast(s.cart.orderCopied);
      window.open(u(SALON_INFO.shopUrl) || './', '_blank', 'noopener,noreferrer');
    });
  }

  // Bundle Modal
  els.bundleModalClose.addEventListener('click', closeBundleModal);
  els.bundleModalBackdrop.addEventListener('click', closeBundleModal);
  els.bundleModalAddBtn.addEventListener('click', () => {
    if (state.bundleModalId) {
      addToCart('bundle', state.bundleModalId);
      closeBundleModal();
    }
  });

  // Lightbox Modal
  els.lightboxClose.addEventListener('click', closeLightbox);
  els.lightboxBackdrop.addEventListener('click', closeLightbox);
  els.lightboxPrev.addEventListener('click', () => stepLightbox(-1));
  els.lightboxNext.addEventListener('click', () => stepLightbox(1));

  // Product 3D Modal
  els.productModalClose.addEventListener('click', closeProductModal);
  els.productModalBackdrop.addEventListener('click', closeProductModal);
  els.modalAddCartBtn.addEventListener('click', () => {
    if (state.productModalId) addToCart('product', state.productModalId);
  });
  els.modalFavBtn.addEventListener('click', () => {
    if (!state.productModalId) return;
    toggleFavorite(state.productModalId);
    renderFavoritesUI();
    renderShopGrid();
    els.modalFavBtn.classList.toggle('is-fav', state.favorites.has(state.productModalId));
  });

  els.modalAngleTabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      els.modalAngleTabs.forEach((x) => x.classList.toggle('is-active', x === tab));
      const mode = tab.getAttribute('data-modal-angle');
      if (product3dViewer) product3dViewer.setAngle(mode);
    });
  });

  // Mobile-First Collapsible Shop Filters
  els.shopFilterToggle.addEventListener('click', () => {
    state.filterDrawerOpen = !state.filterDrawerOpen;
    els.shopFilterToggle.setAttribute('aria-expanded', state.filterDrawerOpen ? 'true' : 'false');
    els.shopFilterDrawer.hidden = !state.filterDrawerOpen;
  });

  els.shopFilterReset.addEventListener('click', () => {
    state.searchQuery = '';
    state.sort = 'featured';
    state.collection = 'all';
    state.category = 'all';
    state.inStockOnly = false;
    state.favoritesOnly = false;
    els.shopSearch.value = '';
    els.shopSort.value = 'featured';
    els.stockToggleBtn.setAttribute('aria-checked', 'false');
    els.colBtns.forEach((x) => {
      const on = x.getAttribute('data-collection') === 'all';
      x.classList.toggle('is-active', on);
      x.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    renderFavoritesUI();
    renderShopFilters();
    renderShopGrid();
  });

  els.shopSearch.addEventListener('input', () => {
    state.searchQuery = els.shopSearch.value;
    renderShopGrid();
  });

  els.shopSort.addEventListener('change', () => {
    state.sort = els.shopSort.value;
    updateFilterBadge();
    renderShopGrid();
  });

  els.viewModeBtns.forEach((b) => {
    b.addEventListener('click', () => {
      state.viewMode = b.getAttribute('data-view-mode');
      els.viewModeBtns.forEach((x) => {
        const on = x === b;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      renderShopGrid();
    });
  });

  els.colBtns.forEach((b) => {
    b.addEventListener('click', () => {
      state.collection = b.getAttribute('data-collection');
      els.colBtns.forEach((x) => {
        const on = x === b;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      updateFilterBadge();
      renderShopGrid();
    });
  });

  els.stockToggleBtn.addEventListener('click', () => {
    state.inStockOnly = !state.inStockOnly;
    els.stockToggleBtn.setAttribute('aria-checked', state.inStockOnly ? 'true' : 'false');
    updateFilterBadge();
    renderShopGrid();
  });

  // Delegated Dynamic Clicks
  document.addEventListener('click', (e) => {
    const modalSvcBtn = e.target.closest('[data-modal-master-svc]');
    if (modalSvcBtn) {
      const [mid, sid] = modalSvcBtn.getAttribute('data-modal-master-svc').split(':');
      state.selectedServices[mid] = Number(sid);
      renderMasterModal();
      return;
    }

    const favBtn = e.target.closest('[data-toggle-fav]');
    if (favBtn) {
      e.stopPropagation();
      toggleFavorite(favBtn.getAttribute('data-toggle-fav'));
      renderFavoritesUI();
      renderShopGrid();
      return;
    }

    if (e.target.closest('[data-stop-card]')) return;

    const openMasterBtn = e.target.closest('[data-open-master-btn], [data-open-master]');
    if (openMasterBtn) {
      const mid = openMasterBtn.getAttribute('data-open-master-btn') || openMasterBtn.getAttribute('data-open-master');
      openMasterModal(mid);
      return;
    }

    const workCatBtn = e.target.closest('[data-work-cat]');
    if (workCatBtn) {
      state.workCategory = workCatBtn.getAttribute('data-work-cat');
      renderWorks();
      if (clipperController) clipperController.refresh();
      return;
    }

    const workMasterBtn = e.target.closest('[data-work-master]');
    if (workMasterBtn) {
      state.workMaster = workMasterBtn.getAttribute('data-work-master');
      renderWorks();
      if (clipperController) clipperController.refresh();
      return;
    }

    const lbBtn = e.target.closest('[data-open-lightbox]');
    if (lbBtn) {
      openLightbox(lbBtn.getAttribute('data-open-lightbox'));
      return;
    }

    const courseCard = e.target.closest('[data-open-course]');
    if (courseCard) {
      openCourseModal(courseCard.getAttribute('data-open-course'));
      return;
    }

    const bundleCard = e.target.closest('[data-open-bundle]');
    if (bundleCard) {
      openBundleModal(bundleCard.getAttribute('data-open-bundle'));
      return;
    }

    const catBtn = e.target.closest('[data-category]');
    if (catBtn) {
      state.category = catBtn.getAttribute('data-category');
      renderShopFilters();
      renderShopGrid();
      return;
    }

    const quickAdd = e.target.closest('[data-quick-add-prod]');
    if (quickAdd) {
      addToCart('product', quickAdd.getAttribute('data-quick-add-prod'));
      return;
    }

    const cartInc = e.target.closest('[data-cart-inc]');
    if (cartInc) {
      changeCartQty(cartInc.getAttribute('data-cart-inc'), 1);
      return;
    }

    const cartDec = e.target.closest('[data-cart-dec]');
    if (cartDec) {
      changeCartQty(cartDec.getAttribute('data-cart-dec'), -1);
      return;
    }

    const openProd = e.target.closest('[data-open-product]');
    if (openProd) {
      openProductModal(openProd.getAttribute('data-open-product'));
    }
  });

  // Keyboard Accessibility
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (state.langDropdownOpen) setLangDropdown(false);
      else if (state.checkoutOpen) {
        if (state.checkoutView !== 'thanks') closeCheckout();
      }
      else if (state.lightboxWorkId) closeLightbox();
      else if (state.masterModalId) closeMasterModal();
      else if (state.courseModalId) closeCourseModal();
      else if (state.bundleModalId) closeBundleModal();
      else if (state.productModalId) closeProductModal();
      else if (state.accountOpen) closeAccountModal();
      else if (state.cartOpen) closeCart();
      else if (state.drawerOpen) closeDrawer();
    } else if (state.lightboxWorkId && e.key === 'ArrowLeft') {
      stepLightbox(-1);
    } else if (state.lightboxWorkId && e.key === 'ArrowRight') {
      stepLightbox(1);
    } else if (e.key === 'Enter' && document.activeElement) {
      if (document.activeElement.hasAttribute('data-open-master')) {
        openMasterModal(document.activeElement.getAttribute('data-open-master'));
      } else if (document.activeElement.hasAttribute('data-open-product')) {
        openProductModal(document.activeElement.getAttribute('data-open-product'));
      }
    }
  });
}

/* ---------- Boot ---------- */
async function boot() {
  const params = new URLSearchParams(window.location.search);
  const rawLang = params.get('lang');
  if (rawLang && LANGS.includes(rawLang)) state.lang = rawLang;
  state.fpsVisible = params.get('fps') === '1';

  if (els.fpsOverlay) els.fpsOverlay.hidden = !state.fpsVisible;
  if (state.reducedMotion) els.html.classList.add('is-reduced-motion');

  wipeOldAccounts();
  const catalogLoad = loadCatalog(); // starts now; the static parts of the page render meanwhile
  setupAccount();
  wireEvents();
  document.addEventListener('click', bookingClick, true);
  account.refresh();
  sendEvent('page_view', { lang: state.lang });
  applyLanguage();

  // Interactive 3D Barber Chair on the hero's right side: loaded after the first screen (lazy three.js)
  loadHeroChair();

  // Initialize Section-2 Strictly-Vertical Macro 60 FPS background (hidden on Hero!)
  clipperController = initMacroClipper(els.bgCanvas, {
    triggerSelector: '#macro-sections',
    onTelemetry({ fps, slowPct, progress, visible }) {
      if (!els.fpsOverlay) return;
      const s = t();
      els.fpsOverlay.textContent = visible
        ? `${fps} fps · ${slowPct}% · ${Math.round(progress * 100)}% ${s.fps.active}`
        : `${fps} fps · ${s.fps.idle}`;
    },
  });
  if (clipperController) {
    clipperController.setReducedMotion(state.reducedMotion);
    clipperController.setTelemetryVisible(state.fpsVisible);
  }

  try {
    const { data, source } = await catalogLoad;
    applyCatalog(data);
    els.html.dataset.catalogSource = source; // 'api' | 'cache' | 'snapshot' (tests and debugging)
    restoreCart();
    renderCatalogSections();
    openOrderFromLink(params);
  } catch (err) {
    console.error('Catalog unavailable:', err);
  }
}

boot();

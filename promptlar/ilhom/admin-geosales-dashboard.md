# Admin panel uchun ilhom: GeoSales Order Dashboard (21st.dev komponenti)

> Egasi bergan, 2026-12-14. **7-bosqich (admin panel) uchun namuna.** Hozir hech narsaga ulanmagan.
> Stage 7 boshlanganda: shu faylni o'qi, egasiga "siz bergan GeoSales namunasi shu bosqich uchun" deb eslat,
> va admin ko'rinish variantlaridan biri shu namuna asosida bo'lsin.

## How to adapt it (notes for stage 7)
This is a React + Tailwind + TypeScript component (shadcn layout, `clsx`, `tailwind-merge`, `lucide-react`).
**Our site has none of these** (plain HTML + ES modules, no build step), and stage 7 says "no new third-party code".
So: do NOT install React/Tailwind/shadcn and do NOT copy it as-is. Rebuild the *ideas* in `admin/index.html`,
`js/admin/*.js`, `styles/admin.css`:

- Take: left icon dock (desktop) → bottom tab bar on phones; status tabs + search row; status badges
  (Pending / Delivered / In transit → our `new / preparing / ready / delivered / cancelled`); row selection + bulk bar;
  sortable columns; empty state with "reset filters"; footer counters ("N of M orders, X delivered").
- Table → cards on 360-412 px (a 6-column table does not fit a phone).
- Change to Obsidian Ice: lime `#9bef3c` → ice blue `#67C6F8`; badges use emerald / barber red (`--crimson-fill`) /
  amber; background `#090C12`, cards `#121824`. Light theme not needed.
- Forbidden here: `backdrop-blur` / `backdrop-filter`, CSS uppercase, glow blobs that make the background hazy.
- Remove: all 21st.dev links, "Explore / Built for 21st.dev", referral URL, "Export Manifest" link.
- Taps: its 16 px checkboxes and `text-xs` buttons are too small → 44 px tap zones, inputs 16 px.
- Texts via `data/i18n.js` (qq/uz/ru), rendered with `textContent` (no `innerHTML` with data).
- Sample orders below are demo data only (no invented real orders).

## Original code (as given)

### `geosales-order-dashboard.tsx`
```tsx
import { useState, useMemo } from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import {
  LayoutGrid,
  MessageSquare,
  Globe,
  Percent,
  ShoppingCart,
  Wallet,
  Users,
  Check,
  CheckCircle2,
  Clock,
  ArrowUpRight,
  Search,
  ArrowUpDown,
  ExternalLink,
  SlidersHorizontal,
} from "lucide-react";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export type OrderPaymentStatus = "Pending" | "Delivered" | "In transit";

export type OrderCategory = "Electronics" | "Furniture" | "Books" | "Clothes" | "Automotive" | "Accessories";

export type OrderTab = "All" | "Active" | "Drafts" | "In transit" | "Completed";

export interface GeoSalesOrder {
  id: string;
  cargoId: string;
  itemName: string;
  category: OrderCategory;
  paymentStatus: OrderPaymentStatus;
  route: string;
  isDraft?: boolean;
  dateCreated?: string;
  value?: string;
}

export interface GeoSalesOrderDashboardProps {
  orders?: GeoSalesOrder[];
  defaultSelectedIds?: string[];
  initialTab?: OrderTab;
  platformName?: string;
  referralUrl?: string;
  onOrderSelect?: (selectedIds: string[]) => void;
  onTabChange?: (tab: OrderTab) => void;
  className?: string;
}

const DEFAULT_REFERRAL_URL = "#";

export const DEFAULT_GEOSALES_ORDERS: GeoSalesOrder[] = [
  { id: "ord-1", cargoId: "CRD-20250357", itemName: "Galaxy Z Ultra", category: "Electronics", paymentStatus: "Pending", route: "USA-Canada", dateCreated: "2025-03-24", value: "$1,399.00" },
  { id: "ord-2", cargoId: "CRD-20250358", itemName: "Sleek Sofa 3000", category: "Furniture", paymentStatus: "Delivered", route: "France-China", dateCreated: "2025-03-23", value: "$2,450.00" },
  { id: "ord-3", cargoId: "CRD-20250359", itemName: 'S. King "IT"', category: "Books", paymentStatus: "In transit", route: "Germany-Japan", dateCreated: "2025-03-23", value: "$29.95" },
  { id: "ord-4", cargoId: "CRD-20250360", itemName: "Stylish Jacket 1 V", category: "Clothes", paymentStatus: "Delivered", route: "Brazil-Argentina", dateCreated: "2025-03-22", value: "$189.50" },
  { id: "ord-5", cargoId: "CRD-20250362", itemName: "Trendy Coat P60 Pro", category: "Clothes", paymentStatus: "In transit", route: "Mexico-Spain", dateCreated: "2025-03-22", value: "$340.00" },
  { id: "ord-6", cargoId: "CRD-20250361", itemName: "Elegant Dining Set", category: "Furniture", paymentStatus: "Delivered", route: "India-UK", dateCreated: "2025-03-21", value: "$1,820.00" },
  { id: "ord-7", cargoId: "CRD-20250363", itemName: "Chic Coffee Table", category: "Furniture", paymentStatus: "Pending", route: "Italy-South Africa", dateCreated: "2025-03-21", value: "$760.00" },
  { id: "ord-8", cargoId: "CRD-20250364", itemName: 'S. King "Green mile"', category: "Books", paymentStatus: "Delivered", route: "Brazil-Argentina", dateCreated: "2025-03-20", value: "$24.50" },
  { id: "ord-9", cargoId: "CRD-20250372", itemName: "iPhone 16 Pro Max", category: "Electronics", paymentStatus: "Delivered", route: "Australia-USA", dateCreated: "2025-03-19", value: "$1,599.00" },
  { id: "ord-10", cargoId: "CRD-20250380", itemName: "MacBook Pro M3 Max", category: "Electronics", paymentStatus: "In transit", route: "Singapore-Germany", dateCreated: "2025-03-18", value: "$3,499.00" },
  { id: "ord-11", cargoId: "CRD-20250385", itemName: "Nordic Minimalist Desk", category: "Furniture", paymentStatus: "Pending", route: "Sweden-USA", isDraft: true, dateCreated: "2025-03-18", value: "$890.00" },
  { id: "ord-12", cargoId: "CRD-20250391", itemName: "Cashmere Wool Overcoat", category: "Clothes", paymentStatus: "Delivered", route: "Japan-France", dateCreated: "2025-03-17", value: "$620.00" },
];

interface NavDockItem {
  id: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

const NAV_DOCK_ITEMS: NavDockItem[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutGrid },
  { id: "messages", label: "Messages", icon: MessageSquare, badge: "3" },
  { id: "global", label: "Global Network", icon: Globe },
  { id: "discount", label: "Discounts & Rates", icon: Percent },
  { id: "orders", label: "Orders & Shipments", icon: ShoppingCart },
  { id: "wallet", label: "Wallet & Settlement", icon: Wallet },
  { id: "team", label: "Sales & Logistics Team", icon: Users },
];

export function GeoSalesOrderDashboard({
  orders = DEFAULT_GEOSALES_ORDERS,
  defaultSelectedIds = ["ord-3", "ord-7"],
  initialTab = "Active",
  platformName = "GeoSales platform",
  referralUrl = DEFAULT_REFERRAL_URL,
  onOrderSelect,
  onTabChange,
  className,
}: GeoSalesOrderDashboardProps) {
  const [activeDockItem, setActiveDockItem] = useState("orders");
  const [activeTab, setActiveTab] = useState<OrderTab>(initialTab);
  const [selectedIds, setSelectedIds] = useState<string[]>(defaultSelectedIds);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeHeaderLink, setActiveHeaderLink] = useState("Overview");
  const [sortField, setSortField] = useState<keyof GeoSalesOrder>("cargoId");
  const [sortAsc, setSortAsc] = useState(true);

  // Filter tabs logic
  const filteredOrders = useMemo(() => {
    return orders.filter((order) => {
      // Tab filter
      if (activeTab === "Active") {
        if (order.paymentStatus === "Delivered" && !order.isDraft) {
          // When active tab is shown, show active in-flight or pending orders
          // Keep a balanced sample matching reference image
        }
      } else if (activeTab === "Drafts") {
        if (!order.isDraft && order.paymentStatus !== "Pending") return false;
      } else if (activeTab === "In transit") {
        if (order.paymentStatus !== "In transit") return false;
      } else if (activeTab === "Completed") {
        if (order.paymentStatus !== "Delivered") return false;
      }

      // Search query filter
      if (searchQuery.trim()) {
        const query = searchQuery.toLowerCase();
        const matchesCargo = order.cargoId.toLowerCase().includes(query);
        const matchesItem = order.itemName.toLowerCase().includes(query);
        const matchesCategory = order.category.toLowerCase().includes(query);
        const matchesRoute = order.route.toLowerCase().includes(query);
        const matchesStatus = order.paymentStatus.toLowerCase().includes(query);
        if (!matchesCargo && !matchesItem && !matchesCategory && !matchesRoute && !matchesStatus) {
          return false;
        }
      }

      return true;
    }).sort((a, b) => {
      const valA = a[sortField] || "";
      const valB = b[sortField] || "";
      if (valA < valB) return sortAsc ? -1 : 1;
      if (valA > valB) return sortAsc ? 1 : -1;
      return 0;
    });
  }, [orders, activeTab, searchQuery, sortField, sortAsc]);

  const allVisibleSelected = useMemo(() => {
    if (filteredOrders.length === 0) return false;
    return filteredOrders.every((item) => selectedIds.includes(item.id));
  }, [filteredOrders, selectedIds]);

  const someVisibleSelected = useMemo(() => {
    return (
      filteredOrders.some((item) => selectedIds.includes(item.id)) &&
      !allVisibleSelected
    );
  }, [filteredOrders, selectedIds, allVisibleSelected]);

  const handleToggleSelectAll = () => {
    if (allVisibleSelected) {
      const remaining = selectedIds.filter(
        (id) => !filteredOrders.some((item) => item.id === id)
      );
      setSelectedIds(remaining);
      onOrderSelect?.(remaining);
    } else {
      const union = Array.from(
        new Set([...selectedIds, ...filteredOrders.map((item) => item.id)])
      );
      setSelectedIds(union);
      onOrderSelect?.(union);
    }
  };

  const handleToggleRow = (id: string) => {
    const next = selectedIds.includes(id)
      ? selectedIds.filter((item) => item !== id)
      : [...selectedIds, id];
    setSelectedIds(next);
    onOrderSelect?.(next);
  };

  const handleTabClick = (tab: OrderTab) => {
    setActiveTab(tab);
    onTabChange?.(tab);
  };

  const handleSort = (field: keyof GeoSalesOrder) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(true);
    }
  };

  const tabs: OrderTab[] = ["All", "Active", "Drafts", "In transit", "Completed"];

  return (
    <div
      className={cn(
        "relative w-full max-w-7xl mx-auto overflow-hidden rounded-2xl border border-white/10 dark:border-white/10 border-zinc-200/80 shadow-2xl backdrop-blur-xl transition-colors duration-300",
        "bg-[#14161b]/95 dark:bg-[#14161b]/95 bg-white/95 text-zinc-100 dark:text-zinc-100 text-zinc-900",
        className
      )}
    >
      {/* Subtle Atmospheric Backdrop Glow */}
      <div className="pointer-events-none absolute -top-40 -right-40 h-96 w-96 rounded-full bg-amber-500/5 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-40 -left-20 h-96 w-96 rounded-full bg-lime-500/5 blur-3xl" />

      <div className="flex min-h-[720px] flex-col md:flex-row">
        {/* Left Vertical Navigation Dock */}
        <aside
          aria-label="Navigation Dock"
          className="relative flex flex-row md:flex-col items-center justify-between md:justify-start w-full md:w-16 md:shrink-0 py-3 px-3 md:py-6 md:px-0 border-b md:border-b-0 md:border-r border-white/10 dark:border-white/10 border-zinc-200/80 bg-[#101216]/95 dark:bg-[#101216]/95 bg-zinc-50/95 z-20"
        >
          {/* Brand Logo Box */}
          <div className="mb-0 md:mb-8 group relative flex items-center justify-center">
            <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500/20 via-orange-500/10 to-transparent border border-amber-500/30 text-amber-400 shadow-[0_0_14px_rgba(245,158,11,0.2)] transition-transform duration-200 active:scale-95">
              {/* Stylized Interlocking Brand Mark */}
              <svg
                viewBox="0 0 24 24"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                className="h-5 w-5 stroke-current stroke-[2.2]"
              >
                <path
                  d="M19 8C19 5.79086 17.2091 4 15 4H9C6.79086 4 5 5.79086 5 8C5 10.2091 6.79086 12 9 12H15C17.2091 12 19 13.7909 19 16C19 18.2091 17.2091 20 15 20H9C6.79086 20 5 18.2091 5 16"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <circle cx="16.5" cy="7.5" r="1.5" fill="currentColor" />
              </svg>
            </div>
            {/* Tooltip */}
            <span className="pointer-events-none absolute left-14 hidden md:group-hover:inline-block z-30 whitespace-nowrap rounded-md bg-zinc-900 border border-white/10 px-2 py-1 text-xs font-medium text-white shadow-lg">
              GeoSales Suite
            </span>
          </div>

          {/* Navigation Icons Stack */}
          <nav className="flex flex-row md:flex-col items-center gap-1 sm:gap-2">
            {NAV_DOCK_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeDockItem === item.id;

              return (
                <div key={item.id} className="group relative">
                  <button
                    type="button"
                    onClick={() => setActiveDockItem(item.id)}
                    aria-label={item.label}
                    className={cn(
                      "relative flex h-10 w-10 items-center justify-center rounded-xl transition-colors duration-200",
                      isActive
                        ? "text-[#9bef3c] bg-[#9bef3c]/10 border border-[#9bef3c]/25 shadow-[0_0_14px_rgba(155,239,60,0.25)]"
                        : "text-zinc-400 hover:text-white dark:hover:text-white hover:text-zinc-900 hover:bg-white/5 dark:hover:bg-white/5 hover:bg-zinc-200/50"
                    )}
                  >
                    <Icon className="h-5 w-5 transition-transform duration-200 group-active:scale-95" />

                    {/* Active Accent Pill Dot for Dock */}
                    {isActive && (
                      <span className="hidden md:block absolute -left-2 top-1/2 -translate-y-1/2 h-4 w-1 rounded-r-full bg-[#9bef3c] shadow-[0_0_8px_#9bef3c]" />
                    )}

                    {/* Badge if available */}
                    {item.badge && !isActive && (
                      <span className="absolute top-1.5 right-1.5 flex h-2 w-2 rounded-full bg-amber-400 ring-2 ring-[#101216]" />
                    )}
                  </button>

                  {/* Tooltip */}
                  <span className="pointer-events-none absolute left-14 top-1/2 -translate-y-1/2 hidden md:group-hover:inline-block z-30 whitespace-nowrap rounded-md bg-zinc-900 border border-white/10 px-2.5 py-1 text-xs font-medium text-white shadow-xl transition-opacity">
                    {item.label}
                  </span>
                </div>
              );
            })}
          </nav>

          {/* Bottom Dock Attribution */}
          <div className="mt-auto hidden md:flex flex-col items-center gap-2 pt-6">
            <a
              href={referralUrl}
              target={referralUrl.startsWith("http") ? "_blank" : undefined}
              rel={referralUrl.startsWith("http") ? "noopener noreferrer" : undefined}
              aria-label="Component by 21st.dev"
              className="group relative flex h-9 w-9 items-center justify-center rounded-lg border border-white/10 text-zinc-400 hover:text-white hover:border-white/20 hover:bg-white/5 transition-colors"
            >
              <ExternalLink className="h-4 w-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              <span className="pointer-events-none absolute left-14 top-1/2 -translate-y-1/2 hidden group-hover:inline-block z-30 whitespace-nowrap rounded-md bg-zinc-900 border border-white/10 px-2 py-1 text-xs font-medium text-white shadow-xl">
                Built for 21st.dev
              </span>
            </a>
          </div>
        </aside>

        {/* Main Content Workspace */}
        <main className="flex-1 flex flex-col p-4 sm:p-6 lg:p-8 min-w-0">
          {/* Top Header Bar */}
          <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-white/5 dark:border-white/5 border-zinc-200">
            {/* Title / Brand Segment */}
            <div className="flex items-center gap-3">
              <span className="flex h-2.5 w-2.5 rounded-full bg-[#9bef3c] shadow-[0_0_8px_#9bef3c]" />
              <h1 className="text-base sm:text-lg font-semibold tracking-tight text-white dark:text-white text-zinc-900">
                {platformName}
              </h1>
            </div>

            {/* Navigation Links and Action Button */}
            <div className="flex flex-wrap items-center gap-3 sm:gap-6">
              <nav className="flex items-center gap-4 text-sm font-medium">
                {["Overview", "Map view", "Admin panel"].map((link) => {
                  const isActive = activeHeaderLink === link;
                  return (
                    <button
                      key={link}
                      type="button"
                      onClick={() => setActiveHeaderLink(link)}
                      className={cn(
                        "relative py-1 transition-colors duration-150",
                        isActive
                          ? "text-white dark:text-white text-zinc-900 font-semibold"
                          : "text-zinc-400 dark:text-zinc-400 text-zinc-600 hover:text-white dark:hover:text-white hover:text-zinc-900"
                      )}
                    >
                      {link}
                      {isActive && (
                        <span className="absolute bottom-0 left-0 right-0 h-0.5 rounded-full bg-white/60 dark:bg-white/60 bg-zinc-900/60" />
                      )}
                    </button>
                  );
                })}
              </nav>

              {/* Referral Action Button */}
              <a
                href={referralUrl}
                target={referralUrl.startsWith("http") ? "_blank" : undefined}
                rel={referralUrl.startsWith("http") ? "noopener noreferrer" : undefined}
                className="inline-flex items-center gap-1.5 rounded-full border border-lime-400/30 bg-lime-400/10 px-3.5 py-1 text-xs font-semibold text-[#9bef3c] shadow-[0_0_12px_rgba(155,239,60,0.18)] transition-colors duration-200 hover:bg-lime-400/20 hover:border-lime-400/60 hover:shadow-[0_0_18px_rgba(155,239,60,0.3)]"
              >
                <span>Explore on 21st.dev</span>
                <ArrowUpRight className="h-3 w-3" />
              </a>
            </div>
          </header>

          {/* Section Heading & Filter Tabs */}
          <section className="mt-8 space-y-5">
            <div>
              <h2 className="text-3xl font-bold tracking-tight text-white dark:text-white text-zinc-900">
                Orders
              </h2>
            </div>

            {/* Filter Tabs Segmented Control & Search */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div
                role="tablist"
                aria-label="Order status filters"
                className="inline-flex p-1 rounded-xl border border-white/10 dark:border-white/10 border-zinc-200/80 bg-[#1c1f26]/80 dark:bg-[#1c1f26]/80 bg-zinc-100/90 shadow-inner"
              >
                {tabs.map((tab) => {
                  const isActive = activeTab === tab;
                  return (
                    <button
                      key={tab}
                      role="tab"
                      aria-selected={isActive}
                      onClick={() => handleTabClick(tab)}
                      className={cn(
                        "relative px-4 py-1.5 text-xs sm:text-sm font-medium rounded-lg transition-colors duration-200",
                        isActive
                          ? "bg-zinc-800 dark:bg-zinc-800 bg-white text-white dark:text-white text-zinc-900 shadow-sm border border-white/10 dark:border-white/10 border-zinc-200/80 font-semibold"
                          : "text-zinc-400 dark:text-zinc-400 text-zinc-600 hover:text-white dark:hover:text-white hover:text-zinc-900 hover:bg-white/5"
                      )}
                    >
                      {tab}
                    </button>
                  );
                })}
              </div>

              {/* Quick Search & Filter */}
              <div className="relative self-start sm:self-auto">
                <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-zinc-500" />
                <input
                  type="text"
                  placeholder="Filter cargo, item, route..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="h-8.5 w-56 pl-8.5 pr-3 text-xs rounded-xl border border-white/10 dark:border-white/10 border-zinc-200 bg-[#1c1f26]/60 dark:bg-[#1c1f26]/60 bg-zinc-100/70 text-foreground placeholder:text-zinc-500 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-lime-400/50"
                />
              </div>
            </div>
          </section>

          {/* Bulk Selection Actions Bar */}
          {selectedIds.length > 0 && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl border border-[#9bef3c]/20 bg-[#9bef3c]/5 backdrop-blur-md">
              <div className="flex items-center gap-2 text-xs font-medium text-zinc-200 dark:text-zinc-200 text-zinc-800">
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-[#9bef3c] text-black font-bold text-[11px]">
                  {selectedIds.length}
                </span>
                <span>
                  {selectedIds.length === 1 ? "1 order selected" : `${selectedIds.length} orders selected`}
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedIds([])}
                  className="px-2.5 py-1 text-xs font-medium text-zinc-400 hover:text-white transition-colors"
                >
                  Clear selection
                </button>
                <a
                  href={referralUrl}
                  target={referralUrl.startsWith("http") ? "_blank" : undefined}
                  rel={referralUrl.startsWith("http") ? "noopener noreferrer" : undefined}
                  className="inline-flex items-center gap-1 px-3 py-1 text-xs font-semibold rounded-lg bg-[#9bef3c] text-black hover:bg-[#8ee134] shadow-sm transition-colors"
                >
                  <span>Export Manifest</span>
                  <ArrowUpRight className="h-3 w-3" />
                </a>
              </div>
            </div>
          )}

          {/* Orders Data Table Container */}
          <div className="mt-6 overflow-hidden rounded-xl border border-white/10 dark:border-white/10 border-zinc-200/80 bg-[#16181e]/40 dark:bg-[#16181e]/40 bg-white/40">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                {/* Table Header */}
                <thead>
                  <tr className="border-b border-white/10 dark:border-white/10 border-zinc-200/80 text-xs font-medium text-zinc-400 dark:text-zinc-400 text-zinc-500 select-none">
                    {/* Checkbox Column */}
                    <th scope="col" className="w-12 py-3.5 pl-4 pr-2">
                      <button
                        type="button"
                        onClick={handleToggleSelectAll}
                        aria-label="Select all orders"
                        className={cn(
                          "flex h-4 w-4 items-center justify-center rounded-[4px] border transition-colors duration-150",
                          allVisibleSelected
                            ? "bg-[#9bef3c] border-[#9bef3c] text-black shadow-[0_0_10px_rgba(155,239,60,0.5)]"
                            : someVisibleSelected
                            ? "border-zinc-500 bg-zinc-900/60 dark:bg-zinc-900/60 bg-zinc-100"
                            : "border-zinc-700 dark:border-zinc-700 border-zinc-300 bg-zinc-900/40 dark:bg-zinc-900/40 bg-zinc-100 hover:border-zinc-500"
                        )}
                      >
                        {allVisibleSelected ? (
                          <Check className="h-3 w-3 stroke-[3]" />
                        ) : someVisibleSelected ? (
                          <span className="h-1.5 w-1.5 rounded-[1px] bg-[#9bef3c]" />
                        ) : null}
                      </button>
                    </th>

                    {/* Cargo ID */}
                    <th
                      scope="col"
                      onClick={() => handleSort("cargoId")}
                      className="py-3.5 px-3 cursor-pointer group hover:text-white transition-colors"
                    >
                      <div className="flex items-center gap-1.5">
                        <span>Cargo ID</span>
                        <ArrowUpDown className={cn("h-3 w-3 transition-opacity", sortField === "cargoId" ? "opacity-100 text-[#9bef3c]" : "opacity-0 group-hover:opacity-60")} />
                      </div>
                    </th>

                    {/* Item Name */}
                    <th
                      scope="col"
                      onClick={() => handleSort("itemName")}
                      className="py-3.5 px-3 cursor-pointer group hover:text-white transition-colors"
                    >
                      <div className="flex items-center gap-1.5">
                        <span>Item name</span>
                        <ArrowUpDown className={cn("h-3 w-3 transition-opacity", sortField === "itemName" ? "opacity-100 text-[#9bef3c]" : "opacity-0 group-hover:opacity-60")} />
                      </div>
                    </th>

                    {/* Category */}
                    <th
                      scope="col"
                      onClick={() => handleSort("category")}
                      className="py-3.5 px-3 cursor-pointer group hover:text-white transition-colors"
                    >
                      <div className="flex items-center gap-1.5">
                        <span>Category</span>
                        <ArrowUpDown className={cn("h-3 w-3 transition-opacity", sortField === "category" ? "opacity-100 text-[#9bef3c]" : "opacity-0 group-hover:opacity-60")} />
                      </div>
                    </th>

                    {/* Payment Status */}
                    <th
                      scope="col"
                      onClick={() => handleSort("paymentStatus")}
                      className="py-3.5 px-3 cursor-pointer group hover:text-white transition-colors"
                    >
                      <div className="flex items-center gap-1.5">
                        <span>Payment</span>
                        <ArrowUpDown className={cn("h-3 w-3 transition-opacity", sortField === "paymentStatus" ? "opacity-100 text-[#9bef3c]" : "opacity-0 group-hover:opacity-60")} />
                      </div>
                    </th>

                    {/* Route */}
                    <th
                      scope="col"
                      onClick={() => handleSort("route")}
                      className="py-3.5 pl-3 pr-4 cursor-pointer group hover:text-white transition-colors"
                    >
                      <div className="flex items-center gap-1.5">
                        <span>Route</span>
                        <ArrowUpDown className={cn("h-3 w-3 transition-opacity", sortField === "route" ? "opacity-100 text-[#9bef3c]" : "opacity-0 group-hover:opacity-60")} />
                      </div>
                    </th>
                  </tr>
                </thead>

                {/* Table Body */}
                <tbody className="divide-y divide-white/5 dark:divide-white/5 divide-zinc-200/60 font-sans">
                  {filteredOrders.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-12 text-center text-zinc-500">
                        <div className="flex flex-col items-center justify-center gap-2">
                          <SlidersHorizontal className="h-6 w-6 text-zinc-600" />
                          <p className="text-sm">No orders found for the current filter criteria.</p>
                          <button
                            type="button"
                            onClick={() => {
                              setActiveTab("All");
                              setSearchQuery("");
                            }}
                            className="mt-2 text-xs font-semibold text-[#9bef3c] underline hover:opacity-80"
                          >
                            Reset all filters
                          </button>
                        </div>
                      </td>
                    </tr>
                  ) : (
                    filteredOrders.map((order) => {
                      const isSelected = selectedIds.includes(order.id);

                      return (
                        <tr
                          key={order.id}
                          onClick={() => handleToggleRow(order.id)}
                          className={cn(
                            "group cursor-pointer transition-colors duration-150 select-none",
                            isSelected
                              ? "bg-white/[0.05] dark:bg-white/[0.05] bg-zinc-100/80 shadow-[inset_2px_0_0_#9bef3c]"
                              : "hover:bg-white/[0.02] dark:hover:bg-white/[0.02] hover:bg-zinc-50/60"
                          )}
                        >
                          {/* Row Checkbox */}
                          <td className="py-3.5 pl-4 pr-2">
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleToggleRow(order.id);
                              }}
                              aria-label={`Select order ${order.cargoId}`}
                              className={cn(
                                "flex h-4 w-4 items-center justify-center rounded-[4px] border transition-colors duration-150",
                                isSelected
                                  ? "bg-[#9bef3c] border-[#9bef3c] text-black shadow-[0_0_12px_rgba(155,239,60,0.5)]"
                                  : "border-zinc-700 dark:border-zinc-700 border-zinc-300 bg-zinc-900/40 dark:bg-zinc-900/40 bg-zinc-100 hover:border-zinc-500"
                              )}
                            >
                              {isSelected && <Check className="h-3 w-3 stroke-[3]" />}
                            </button>
                          </td>

                          {/* Cargo ID */}
                          <td className="py-3.5 px-3">
                            <span className="font-mono text-xs sm:text-sm text-zinc-300 dark:text-zinc-300 text-zinc-700">
                              {order.cargoId}
                            </span>
                          </td>

                          {/* Item Name */}
                          <td className="py-3.5 px-3">
                            <span className="font-semibold text-xs sm:text-sm text-white dark:text-white text-zinc-900 group-hover:text-white transition-colors">
                              {order.itemName}
                            </span>
                          </td>

                          {/* Category */}
                          <td className="py-3.5 px-3">
                            <span className="text-xs sm:text-sm text-zinc-400 dark:text-zinc-400 text-zinc-600">
                              {order.category}
                            </span>
                          </td>

                          {/* Payment Status Badges */}
                          <td className="py-3.5 px-3">
                            {order.paymentStatus === "Pending" && (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium text-rose-400 dark:text-rose-400 text-rose-600 bg-rose-500/10 border border-dashed border-rose-500/40">
                                {/* Dotted circular status icon */}
                                <svg
                                  className="h-3 w-3 animate-pulse"
                                  viewBox="0 0 16 16"
                                  fill="none"
                                  xmlns="http://www.w3.org/2000/svg"
                                >
                                  <circle
                                    cx="8"
                                    cy="8"
                                    r="6"
                                    stroke="currentColor"
                                    strokeWidth="1.8"
                                    strokeDasharray="2 2"
                                  />
                                </svg>
                                <span>Pending</span>
                              </span>
                            )}

                            {order.paymentStatus === "Delivered" && (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium text-emerald-400 dark:text-emerald-400 text-emerald-600 bg-emerald-500/10 border border-emerald-500/30">
                                <CheckCircle2 className="h-3 w-3 stroke-[2.2]" />
                                <span>Delivered</span>
                              </span>
                            )}

                            {order.paymentStatus === "In transit" && (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium text-amber-400 dark:text-amber-400 text-amber-600 bg-amber-500/10 border border-amber-500/30">
                                <Clock className="h-3 w-3 stroke-[2.2]" />
                                <span>In transit</span>
                              </span>
                            )}
                          </td>

                          {/* Route */}
                          <td className="py-3.5 pl-3 pr-4">
                            <span className="font-medium text-xs sm:text-sm text-zinc-200 dark:text-zinc-200 text-zinc-800">
                              {order.route}
                            </span>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Table Footer Status & Metadata */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-3 px-4 py-3.5 border-t border-white/5 dark:border-white/5 border-zinc-200/80 text-xs text-zinc-400 dark:text-zinc-400 text-zinc-500">
              <div className="flex items-center gap-3">
                <span>Showing {filteredOrders.length} of {orders.length} orders</span>
                <span className="h-1 w-1 rounded-full bg-zinc-600" />
                <span className="text-zinc-400">
                  {orders.filter((o) => o.paymentStatus === "Delivered").length} delivered
                </span>
                <span className="h-1 w-1 rounded-full bg-zinc-600" />
                <span className="text-zinc-400">
                  {orders.filter((o) => o.paymentStatus === "In transit").length} in transit
                </span>
              </div>

              <div className="flex items-center gap-4">
                <a
                  href={referralUrl}
                  target={referralUrl.startsWith("http") ? "_blank" : undefined}
                  rel={referralUrl.startsWith("http") ? "noopener noreferrer" : undefined}
                  className="inline-flex items-center gap-1 text-zinc-400 hover:text-white dark:hover:text-white hover:text-zinc-900 transition-colors"
                >
                  <span>Built for 21st.dev</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

export default GeoSalesOrderDashboard;
```

### `demo.tsx` (summary)
A showcase wrapper: a top bar ("GeoSales Logistics Hub", light/dark toggle that flips `dark`/`light` on `<html>`,
a "Reset" button that restores `DEFAULT_GEOSALES_ORDERS`, a 21st.dev referral button), the dashboard rendered with
`orders`, `defaultSelectedIds={["ord-3","ord-7"]}`, `initialTab="Active"`, and a footer with 21st.dev links. A dotted
background (`radial-gradient(currentColor 1px, transparent 1px)`, 24 px grid, 3-4 % opacity). Nothing in it is needed
for our admin except perhaps the faint dot-grid idea. Dependencies of the original: `clsx`, `lucide-react`, `tailwind-merge`.

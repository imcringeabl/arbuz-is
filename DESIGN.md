\# Design notes — Arbuz IS



Author: Abilmazhin Arsen (designer / editor).



This file explains how the system looks and why. All values live in `static/tokens.css`, so the look can be changed in one place.



\## Idea



Arbuz means watermelon. The interface is green like the rind, with a red accent like the inside. Green is calm to look at during a long shift in the warehouse. Red is kept for warnings (low stock, out of stock), so it always means "look here".



\## Colors



| Name | Value | Used for |

|---|---|---|

| Paper | `#F4F8F1` | Page background |

| Sheet | `#FFFFFF` | Cards, tables, forms |

| Ink | `#16352A` | Main text |

| Muted | `#5A6E63` | Secondary text, labels |

| Accent | `#15803D` | Buttons, links, focus ring |

| Accent dark | `#116632` | Hover and pressed buttons |

| Soft green | `#DCF5E3` | Tags and highlighted rows |

| Melon | `#C8323A` | Low-stock alert, out-of-stock badge, warning numbers |

| Melon soft | `#FDE8E8` | Background of warnings |



\## Fonts



\- \*\*Fredoka\*\* for headings: round and friendly, fits a food shop.

\- \*\*Nunito Sans\*\* for text, numbers and tables: easy to read in small sizes.

\- If the fonts don't load, the system font is used.



\## Mobile layout



The shop is mobile-first, because customers order from a phone. We checked it on a 375 px screen.



| Screen width | What changes |

|---|---|

| Under 960 px | Two-column pages become one column; the menu moves to its own row; dashboard numbers go 2 in a row |

| Under 640 px | Catalog shows 2 products in a row; smaller cards and headings; buttons and inputs are at least 44 px high so they are easy to tap; inputs use 16 px text so the phone doesn't zoom in |



\## Components



\- \*\*Product card:\*\* photo, name, pack size, price in ₸, "+ Add" button. A red "Out of stock" badge when stock is 0.

\- \*\*Quantity stepper:\*\* minus and plus buttons in the cart; it stops at the stock amount.

\- \*\*Order timeline:\*\* five steps (New, Paid, Packing, On the way, Delivered) with the time of each step.

\- \*\*Low-stock bar:\*\* red bar at the top for staff and the manager, with a link to Stock.

\- \*\*Stat tile:\*\* one big number on the dashboard with a short note about the decision it supports.



\## Accessibility



\- Text and background colors have strong contrast.

\- Every button and link has a visible green focus ring for keyboard users.

\- If the phone or computer asks for less motion, animations are switched off.



\## Photos



Product photos come from Wikipedia and Wikimedia Commons under free licences. The backgrounds were removed so all cards look the same. Each photo's source is in `static/img/products/credits.json` and on the \*\*Photo credits\*\*


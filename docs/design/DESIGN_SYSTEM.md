# UI/UX Design Requirements and Visual References

## Design references

The StyleMarket project contains approved visual design references inside the `docs/design/` directory.

These images represent my preferred visual direction for the platform.

Before planning or implementing any frontend interfaces, inspect all provided reference images and analyze their:

- Color palette and visual identity.
- Typography and font hierarchy.
- Page layouts and content organization.
- Navigation structure.
- Product and seller card designs.
- Buttons, forms and interactive elements.
- Spacing, borders, shadows and corner radii.
- Backgrounds and surface treatments.

Treat these images as the primary visual references throughout frontend development.

## Visual identity

StyleMarket should have a modern, premium, elegant and approachable fashion marketplace identity.

Use the following proposed color palette as a starting point, refining it based on the actual reference images:

| Design token   | Color   |
| -------------- | ------- |
| Primary        | #7C3AED |
| Primary dark   | #5B21B6 |
| Primary soft   | #EDE9FE |
| Background     | #F8F7FC |
| Surface        | #FFFFFF |
| Primary text   | #1F2937 |
| Secondary text | #6B7280 |
| Border         | #E5E7EB |
| Success        | #16A34A |
| Danger         | #DC2626 |

Establish a centralized design system using semantic design tokens, CSS variables and Tailwind CSS. Avoid scattering hardcoded colors throughout components.

Use clean modern typography, generous whitespace, subtle shadows, rounded components and high-quality product imagery.

## Customer onboarding page

Implement a welcoming first-visit experience that introduces StyleMarket and explains the benefits of providing a phone number.

Include:

- A clear welcome message.
- An explanation of product arrival and restock notifications.
- Phone number input with Tanzania's +255 country code.
- Explicit notification consent.
- A Continue button.
- A Skip for now option.
- Phone verification when applicable.

The experience should feel welcoming rather than restrictive.

## Marketplace discovery page

Implement a modern fashion discovery experience containing:

- Search functionality.
- Product categories.
- Latest products.
- Seller discovery cards.
- Follow and unfollow functionality.
- Product availability indicators.
- Product filtering and sorting.
- Responsive product grids.
- Become a Seller functionality.

## Individual seller profile page

When a customer selects a seller, display a dedicated storefront containing:

- Store cover image.
- Seller logo or profile picture.
- Store name and description.
- Follow or unfollow button.
- Seller contact information.
- Store-specific product search and filtering.
- Product collections and categories.
- Product cards displaying prices, images and availability.

## Product details

Provide a dedicated product details experience containing product images, descriptions, prices, available sizes, colors, variants, availability, comments, inquiries and seller contact options.

Do not introduce shopping carts, checkout, online payments or unsupported ratings.

## Seller and administrator interfaces

Extend the same visual identity to seller dashboards, authentication pages, product management interfaces and platform administration pages.

Maintain consistency while adapting layouts to the functional requirements of each user role.

## UI/UX skills and design autonomy

Identify and utilize relevant installed UI/UX, interface design and layout skills throughout implementation.

You are authorized to make independent design decisions concerning typography, spacing, component composition, responsiveness, animations and interaction patterns, provided they remain consistent with the approved visual references.

Do not reproduce visual references blindly where usability, accessibility or responsiveness can be improved.

## Interaction and usability standards

Implement:

- Responsive desktop, tablet and mobile layouts.
- Skeleton loading states.
- Accessible forms and validation messages.
- Premium confirmation modals.
- Toast notifications.
- Meaningful empty and error states.
- Subtle animations and transitions.
- Consistent hover, focus and disabled states.
- Reusable UI components.

All implemented functionality must integrate with the Django REST API.

## Initial design assignment

Before implementing the frontend:

1. Inspect the provided design references.
2. Extract their visual characteristics.
3. Propose a centralized design system.
4. Identify reusable UI components.
5. Establish page layouts and responsive behavior.
6. Document the visual design decisions.
7. Present the proposed frontend architecture for review.

Preserve the existing Next.js installation and do not initialize a replacement project.

---
name: Culinary Intelligence System
colors:
  surface: '#f9f9f9'
  surface-dim: '#dadada'
  surface-bright: '#f9f9f9'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f3f3'
  surface-container: '#eeeeee'
  surface-container-high: '#e8e8e8'
  surface-container-highest: '#e2e2e2'
  on-surface: '#1a1c1c'
  on-surface-variant: '#5b403f'
  inverse-surface: '#2f3131'
  inverse-on-surface: '#f1f1f1'
  outline: '#8f6f6e'
  outline-variant: '#e4bebc'
  surface-tint: '#bb162c'
  primary: '#b7122a'
  on-primary: '#ffffff'
  primary-container: '#db313f'
  on-primary-container: '#fffbff'
  inverse-primary: '#ffb3b1'
  secondary: '#7c5800'
  on-secondary: '#ffffff'
  secondary-container: '#feb700'
  on-secondary-container: '#6b4b00'
  tertiary: '#5c5c5c'
  on-tertiary: '#ffffff'
  tertiary-container: '#757474'
  on-tertiary-container: '#fffcfb'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#ffdad8'
  primary-fixed-dim: '#ffb3b1'
  on-primary-fixed: '#410007'
  on-primary-fixed-variant: '#92001c'
  secondary-fixed: '#ffdea8'
  secondary-fixed-dim: '#ffba20'
  on-secondary-fixed: '#271900'
  on-secondary-fixed-variant: '#5e4200'
  tertiary-fixed: '#e4e2e1'
  tertiary-fixed-dim: '#c8c6c6'
  on-tertiary-fixed: '#1b1c1c'
  on-tertiary-fixed-variant: '#474747'
  background: '#f9f9f9'
  on-background: '#1a1c1c'
  surface-variant: '#e2e2e2'
typography:
  display-lg:
    fontFamily: DM Sans
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: DM Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.01em
  headline-lg-mobile:
    fontFamily: DM Sans
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 36px
  headline-md:
    fontFamily: DM Sans
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  title-lg:
    fontFamily: DM Sans
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: DM Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-sm:
    fontFamily: DM Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: DM Sans
    fontSize: 12px
    fontWeight: '700'
    lineHeight: 16px
    letterSpacing: 0.05em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  xs: 4px
  sm: 12px
  md: 16px
  lg: 24px
  xl: 32px
  container-margin-mobile: 16px
  container-margin-desktop: 40px
  gutter: 16px
---

## Brand & Style

The brand personality is **confident, epicurean, and intuitive**. It avoids the clinical "coldness" of standard AI by grounding its intelligence in a warm, food-forward aesthetic. The design style follows a **Modern Corporate** approach with **Tactile** influences—prioritizing high-quality food photography and clear information architecture while using subtle depth to make elements feel touchable and inviting.

Targeting urban food enthusiasts, the UI evokes an emotional response of discovery and reliability. It feels like a high-end concierge: sophisticated enough to know the best spots, but accessible enough for a daily lunch search. AI features are integrated seamlessly through organic motion and "sparkle" iconography rather than neon gradients, maintaining a premium, human-centric feel.

## Colors

The palette is anchored by a vibrant **Crave Red (#E23744)**, designed to stimulate appetite and signify action. This is balanced by an **Off-White (#F8F8F8)** base and **Warm Gray (#EDEDED)** surfaces to prevent visual fatigue and provide a sophisticated backdrop for colorful food imagery.

A **Saffron Gold (#FFB800)** is used exclusively for ratings and "Must-Try" accolades, providing a high-contrast secondary accent that feels premium. Text utilizes a deep **Charcoal (#2D2D2D)** rather than pure black to maintain a softer, more organic reading experience. High contrast ratios (7:1 for small text) are enforced across all interactive elements to ensure accessibility in bright, outdoor urban environments.

## Typography

This design system utilizes **DM Sans** across all levels to achieve a clean, geometric, and modern look. The typographic scale is designed for rapid scanning; restaurant names utilize `headline-md` or `title-lg` to stand out against secondary metadata like distance or price range.

For mobile-first urban navigation, `headline-lg-mobile` ensures that section headers remain legible while walking. We utilize tight letter-spacing on display styles to create a "locked-in" editorial feel, while body text maintains standard tracking to optimize readability for long-form reviews and descriptions.

## Layout & Spacing

The layout is built on an **8px base-unit system**, ensuring consistent vertical rhythm. On mobile, we utilize a **4-column fluid grid** with 16px side margins. On desktop, the system expands to a **12-column fixed grid** (max-width 1200px) to maintain a premium editorial layout.

Spacing is used to group related information; for example, the distance between a restaurant's name and its rating is `xs` (4px), while the gap between separate restaurant cards is `lg` (24px). This "proximity-first" logic helps users process dense information about locations and cuisines quickly.

## Elevation & Depth

Visual hierarchy is conveyed through **Tonal Layering** and **Ambient Shadows**. The background sits at Level 0 (#F8F8F8). Primary content cards sit at Level 1, using a white background and a very soft, diffused shadow: `0px 4px 20px rgba(0, 0, 0, 0.04)`. 

For AI-powered recommendations or "Featured" spots, we use a subtle Level 2 elevation with a slightly tighter shadow and a 1px border in `surface_warm_hex`. This creates a "lifted" effect that signals importance without using aggressive colors. Modal overlays and bottom sheets (common in the mobile experience) use a Level 3 elevation with a backdrop blur (12px) to maintain context of the underlying map or list.

## Shapes

The shape language is defined by **generous, friendly curves**. Standard UI components like input fields and small buttons use a `0.5rem (8px)` radius. For the primary restaurant cards and main action containers, we use `rounded-lg (16px)` to create a softer, more modern aesthetic that feels approachable.

Pill-shapes are reserved for "Tags" (cuisine types) and "Status Indicators" (Open/Closed), providing a clear visual distinction from the rectangular structure of the main cards.

## Components

### Buttons
Primary buttons are solid `primary_color_hex` with white text, using `rounded-lg` corners. Secondary buttons use a "ghost" style with a 1.5px border. AI-specific buttons include a subtle shimmer animation on hover or a small, single-color sparkle icon.

### Cards
Restaurant cards are the heart of the system. They feature a top-heavy layout with a large aspect-ratio image (16:9), followed by a padding-heavy content area. Ratings are displayed as a "floating badge" in the top right corner of the image for immediate visibility.

### Inputs
Search bars use a Level 1 elevation (subtle shadow) rather than a border, making them feel like an integrated part of the interface. On focus, the shadow intensifies and a thin primary-color ring appears.

### AI Badges
To denote AI-generated insights (e.g., "AI says: Great for quiet dates"), we use a soft tint of the primary color as a background for a small chip, accompanied by a custom "Spark" icon. This avoids the "AI Purple" trope while still feeling intelligent and special.

### Lists & Chips
Filter chips are pill-shaped and use `surface_warm_hex` when inactive, turning `primary_color_hex` with white text when selected. This provides a clear, tactile feedback loop for users narrowing down their choices.
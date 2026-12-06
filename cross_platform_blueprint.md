# Cross-Platform Blueprint

## Detection
- **Existing Platform (Source):** Web. The `/app/frontend` directory contains a full React web application (Create React App/Craco) with routing (`react-router-dom`), UI components (Radix UI, Tailwind CSS), and state management (`@tanstack/react-query`).
- **Target Platform (Adding):** Mobile. The `/app/mobile` directory is currently a blank Expo scaffolding with basic `expo-router` setup and `react-native`.
- **Evidence:** `/app/frontend/package.json` contains web-specific packages (`react-dom`, `react-router-dom`, `react-webcam`, `leaflet`), whereas `/app/mobile/package.json` has `expo`, `react-native`, and `expo-router`.

## Existing App Map (Web Frontend)
**Primary Screens & Routes:**
- **Auth Flow:** `AuthPage` (`/login`, `/register`), `VerifyEmailPage`, `ResetPasswordPage`.
- **Home/Dashboard (`/home`):** User dashboard, quests (`DailyQuests.jsx`), active hunts, alerts.
- **Scan/Capture (`/capture`):** `ScanPage`, allowing users to scan vehicles via camera (`react-webcam`) or manual entry.
- **Garage (`/garage`):** User's collection of scanned/owned vehicles (`RoutesGrid.jsx`, `Gallery.jsx`).
- **Feed (`/feed`):** Social feed showing global or local activity (`FeedCard.jsx`).
- **Map (`/map`):** Interactive map showing points of interest/vehicles (`react-leaflet`).
- **Routes (`/routes/new`, `/routes/:id`):** Drive/trip tracking maps and details (`RouteRecordPage`, `RouteMap.jsx`).
- **Encyclopedia (`/encyclopedia/:key`):** Database of vehicle makes, models, and types (`EncyclopediaBrowser.jsx`).
- **Events (`/events/:id`):** Vehicle meetups/shows detail and RSVP (`EventDetailPage`, `EventForm.jsx`).
- **Profile (`/profile`, `/u/:userId`):** User settings, public profiles, and follower stats.
- **Settings (`/settings`):** App preferences, themes, account management.

**Key Components & State:**
- **Contexts:** `AuthContext`, `ThemeContext`, `SettingsContext`, `NavigationManager`.
- **Navigation:** `BottomTabBar.jsx` for main mobile-like web navigation.
- **Data Fetching:** React Query (`@tanstack/react-query`) is heavily utilized for API interactions.

## Shared Backend API Surface
The backend (`/app/backend/server.py`) is shared and provides the following core endpoints for reuse on mobile:

**Auth & Users**
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`
- `GET /api/auth/me`, `GET /api/auth/session`
- `GET /api/profile`, `PUT /api/profile` (Update user info)
- `GET /api/users/{user_id}/public` (View public profile)
- `POST /api/users/{user_id}/follow`, `POST /api/users/{user_id}/unfollow`

**Capture & Garage**
- `POST /api/recognize` (Identify vehicle via image base64, lat/lng)
- `POST /api/capture/manual` (Add vehicle without AI)
- `GET /api/garage` (List user's vehicles)
- `GET /api/garage/{record_id}` (Details of a vehicle)
- `POST /api/garage/{record_id}/collect`, `PUT /api/garage/{record_id}/notes`, `PUT /api/garage/{record_id}/owned`
- `DELETE /api/garage/{record_id}`

**Routes (Drive Tracking)**
- `POST /api/routes` (Save a route with GPS points)
- `GET /api/routes`, `GET /api/routes/{route_id}`
- `DELETE /api/routes/{route_id}`

**Social, Events & Feed**
- `GET /api/feed` (Global/community vehicle scans feed)
- `GET /api/events`, `POST /api/events`, `GET /api/events/{event_id}`
- `POST /api/events/{event_id}/checkin`
- `POST /api/community/react` (Like/React to content)
- `GET /api/notifications`

**System & Settings**
- `PUT /api/settings`
- `GET /api/encyclopedia`

## Data Models & Integrations
- **Data Models:** `CarRecord` (vehicles), `RouteCreate` (GPS paths), `EventCreate` (meetups), `User/Profile` schemas. These rely on MongoDB.
- **AI Integrations:** Gemini API used for vehicle recognition (`/api/recognize`) and sprite generation. The API accepts `image_base64`.
- **Payments/Billing:** Web uses Paddle (`@paddle/paddle-js`). **Note for Mobile Target:** Native mobile apps cannot use Paddle for digital goods due to App Store / Google Play guidelines; in-app purchases (IAP) via RevenueCat or direct native modules will be required for subscriptions.
- **Push Notifications:** Web uses VAPID keys for browser push. Mobile will need Expo Push Tokens mapped to the user profile instead.

## Port Requirements (Target Platform: Mobile)
**General Mobile Architecture:**
- Use `expo-router` for file-based routing within `app/`. (e.g. `app/(tabs)/index.tsx` for Home).
- Standard React Native primitives: `<View>`, `<Text>`, `<ScrollView>`, `<TouchableOpacity>`. Replace `onClick` with `onPress`.
- UI Styling: Standard `StyleSheet` instead of Tailwind CSS, as `nativewind` is not configured in the mobile `package.json`.
- Environment Variables: Connect to backend via `EXPO_PUBLIC_BACKEND_URL` instead of `REACT_APP_BACKEND_URL`.

**Screen-by-Screen Translation:**
- **Auth (Login/Register):** `app/login.tsx` and `app/register.tsx`. Use `expo-secure-store` to manage the authentication token if the backend is converted to token-based, or ensure React Native handles the `Cookie` headers properly via API clients.
- **Home/Dashboard:** `app/(tabs)/index.tsx`. Recreate daily quests and alerts.
- **Camera Scanner:** `app/(tabs)/capture.tsx`. Web's `react-webcam` MUST be replaced with `expo-camera`. Ensure permissions (`Camera.requestCameraPermissionsAsync()`) are handled. Capture image as base64 to send to `/api/recognize`.
- **Garage:** `app/(tabs)/garage.tsx`. Recreate list and gallery views using `<FlatList>` for performance over `<ScrollView>`.
- **Feed:** `app/(tabs)/feed.tsx`. Infinite scrolling `<FlatList>` consuming `/api/feed`.
- **Map & Routes:** Replace `react-leaflet` with `react-native-maps`. Requires setting up API keys for Google Maps / Apple Maps in Expo config if needed. Handling live GPS tracking requires `expo-location` (foreground and potentially background).
- **Events & Profile:** Stack screens via `expo-router` (`app/event/[id].tsx`, `app/user/[id].tsx`).
- **Icons & Graphics:** Convert `lucide-react` usage to `@expo/vector-icons` or `lucide-react-native`.

## Open Questions / Risks
- **Authentication Handshake:** The backend utilizes `auth_mod.COOKIE_NAME` and CSRF tokens heavily. Expo / React Native `fetch` behavior with cookies can be tricky across iOS/Android. We may need to adapt the mobile app to pass tokens via `Authorization: Bearer <token>` instead of relying solely on cookie persistence, or explicitly handle cookies.
- **In-App Purchases:** The web app billing uses Paddle. For mobile app store compliance, we'll likely need to strip out Paddle and implement Expo In-App Purchases or handle billing externally. Should billing be excluded from the MVP mobile port?
- **Background Location:** Does route tracking (`/routes/new`) require tracking the user while the app is backgrounded? If so, `expo-location` background tasks must be specifically configured and handled carefully for App Store review.
- **Map Providers:** Will we rely on default Apple/Google maps via `react-native-maps`, or use a custom tile provider like the web `react-leaflet` does?
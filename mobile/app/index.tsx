import { Redirect } from "expo-router";
import { useAuth } from "@/src/auth/AuthContext";
import { Loading } from "@/src/components/Screen";
import { View } from "react-native";
import { useTheme } from "@/src/theme";

export default function Index() {
  const { ready } = useAuth();
  const { colors } = useTheme();
  if (!ready) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.surface }}>
        <Loading />
      </View>
    );
  }
  // Guests and signed-in members both land in the app (matches the web's
  // no-login-wall home); signed-out writes nudge toward sign-up.
  return <Redirect href="/(tabs)" />;
}

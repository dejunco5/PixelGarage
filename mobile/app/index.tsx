import { Redirect } from "expo-router";
import { useEffect, useState } from "react";
import { View } from "react-native";
import { useAuth } from "@/src/auth/AuthContext";
import { Loading } from "@/src/components/Screen";
import { storage } from "@/src/utils/storage";
import { ONBOARDED_KEY } from "@/app/onboarding";
import { useTheme } from "@/src/theme";

export default function Index() {
  const { ready, isAuthed } = useAuth();
  const { colors } = useTheme();
  const [onboarded, setOnboarded] = useState<boolean | null>(null);

  useEffect(() => {
    storage.getItem<boolean>(ONBOARDED_KEY, false).then((v) => setOnboarded(!!v));
  }, []);

  if (!ready || onboarded === null) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.surface }}>
        <Loading />
      </View>
    );
  }
  // First-time, signed-out visitors see the intro; everyone else goes to the app.
  if (!onboarded && !isAuthed) return <Redirect href="/onboarding" />;
  return <Redirect href="/(tabs)" />;
}

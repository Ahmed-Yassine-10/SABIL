import { ToggleButton, ToggleButtonGroup } from "@mui/material";
import { useTranslation } from "react-i18next";

export default function LanguageSwitcher() {
  const { i18n } = useTranslation();
  const lang = i18n.language === "ar" ? "ar" : "fr";

  return (
    <ToggleButtonGroup
      value={lang}
      exclusive
      size="small"
      aria-label="Language"
      onChange={(_, v) => v && i18n.changeLanguage(v)}
    >
      <ToggleButton value="fr" aria-label="Français" sx={{ px: 1.5, py: 0.5, fontSize: 13 }}>
        FR
      </ToggleButton>
      <ToggleButton value="ar" aria-label="العربية" sx={{ px: 1.5, py: 0.5, fontSize: 15 }}>
        ع
      </ToggleButton>
    </ToggleButtonGroup>
  );
}

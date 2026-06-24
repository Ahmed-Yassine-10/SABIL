import { IconButton, Tooltip } from "@mui/material";
import { AnimatePresence, motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useColorMode } from "../theme/ColorModeContext";

export default function ModeToggle() {
  const { mode, toggle } = useColorMode();
  const dark = mode === "dark";
  return (
    <Tooltip title={dark ? "Light mode" : "Dark mode"}>
      <IconButton onClick={toggle} aria-label="Toggle color mode" color="inherit" sx={{ width: 40, height: 40 }}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={mode}
            initial={{ rotate: -90, opacity: 0, scale: 0.6 }}
            animate={{ rotate: 0, opacity: 1, scale: 1 }}
            exit={{ rotate: 90, opacity: 0, scale: 0.6 }}
            transition={{ duration: 0.2 }}
            style={{ display: "inline-flex" }}
          >
            {dark ? <Sun size={20} /> : <Moon size={20} />}
          </motion.span>
        </AnimatePresence>
      </IconButton>
    </Tooltip>
  );
}

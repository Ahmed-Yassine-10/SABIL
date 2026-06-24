import { Box, Stack, Typography } from "@mui/material";
import { alpha } from "@mui/material/styles";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export default function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: LucideIcon;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <Stack alignItems="center" spacing={1.5} sx={{ textAlign: "center", py: 6, px: 3 }}>
      <Box
        sx={{
          width: 64,
          height: 64,
          borderRadius: 3,
          display: "grid",
          placeItems: "center",
          color: "primary.main",
          bgcolor: (t) => alpha(t.palette.primary.main, 0.1),
        }}
      >
        <Icon size={30} strokeWidth={1.75} />
      </Box>
      <Typography variant="h6">{title}</Typography>
      {description && (
        <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 420 }}>
          {description}
        </Typography>
      )}
      {action && <Box sx={{ pt: 1 }}>{action}</Box>}
    </Stack>
  );
}

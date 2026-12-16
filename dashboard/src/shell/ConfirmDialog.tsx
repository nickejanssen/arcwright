import Sheet from "./Sheet";

interface ConfirmDialogProps {
  text: string;
  yesLabel: string;
  noLabel: string;
  onYes: () => void;
  onNo: () => void;
}

// Asks once before an action that cannot be taken back. Choosing "no", or
// dismissing the sheet, sends nothing.
export default function ConfirmDialog(props: ConfirmDialogProps) {
  return (
    <Sheet
      text={props.text}
      onDismiss={props.onNo}
      actions={[
        { label: props.yesLabel, onPress: props.onYes },
        { label: props.noLabel, onPress: props.onNo, quiet: true },
      ]}
    />
  );
}


import torch

from data import prepare_data
from model import OffensiveClassifier
from sklearn.metrics import classification_report, confusion_matrix

# set up
X_train, X_val, X_test, y_train, y_val, y_test = prepare_data()

X_train = torch.tensor(X_train.toarray(), dtype=torch.float32)
X_val = torch.tensor(X_val.toarray(), dtype=torch.float32)
X_test = torch.tensor(X_test.toarray(), dtype=torch.float32)

y_train = torch.tensor(y_train.to_numpy(), dtype=torch.float32)
y_val = torch.tensor(y_val.to_numpy(), dtype=torch.float32)
y_test = torch.tensor(y_test.to_numpy(), dtype=torch.float32)

print("Training shape:", X_train.shape)
print("Validation shape:", X_val.shape)
print("Testing shape:", X_test.shape)

print("Training labels:", y_train.shape)
print("Validation labels:", y_val.shape)
print("Testing labels:", y_test.shape)

model = OffensiveClassifier(input_size=X_train.shape[1])

criterion = torch.nn.BCEWithLogitsLoss()

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001,
    weight_decay=0.0001
)

best_val_loss = float("inf")
patience = 2
epochs_without_improvement = 0
epochs = 10
batch_size = 32

# training
for epoch in range(epochs):

    model.train()
    total_loss = 0

    for i in range(0, len(X_train), batch_size):

        batch_X = X_train[i:i+batch_size]
        batch_y = y_train[i:i+batch_size].unsqueeze(1)

        optimizer.zero_grad()

        output = model(batch_X)
        loss = criterion(output, batch_y)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    average_loss = total_loss / (
        (len(X_train) + batch_size - 1) // batch_size
    )

    model.eval()

    with torch.no_grad():
        val_output = model(X_val)

        val_loss = criterion(
            val_output,
            y_val.unsqueeze(1)
        )
    # if youre losing less than before, keep going
    if val_loss.item() < best_val_loss:

        best_val_loss = val_loss.item()
        epochs_without_improvement = 0

        torch.save(model.state_dict(), "best_model.pth")

    else:
        epochs_without_improvement += 1

    print(
        f"Epoch {epoch+1}/{epochs}, "
        f"Training Loss: {average_loss:.4f}, "
        f"Validation Loss: {val_loss.item():.4f}"
    )
    # if multiple in a row dont improve, stop
    if epochs_without_improvement >= patience:
        print("Early stopping triggered!")
        break

model.load_state_dict(
    torch.load("best_model.pth", weights_only=True)
)

# validate
model.eval()

with torch.no_grad():
    val_output = model(X_val)
    predictions = (torch.sigmoid(val_output) >= 0.4).int()

y_pred = predictions.squeeze().numpy()
y_true = y_val.numpy()

print("\nValidation Results:")
print(classification_report(
    y_true,
    y_pred,
    target_names=["Inoffensive", "Offensive"]
))

print("Confusion Matrix:")
print(confusion_matrix(y_true, y_pred))

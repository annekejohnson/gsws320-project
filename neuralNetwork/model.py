
import torch
import torch.nn as nn
import torch.nn.functional as F

class OffensiveClassifier(nn.Module):
    def __init__(self, input_size):
        super().__init__()

        self.layer1 = nn.Linear(input_size, 128)
        self.dropout = nn.Dropout(0.3)
        self.layer2 = nn.Linear(128, 1)

    def forward(self, x):
        x = self.layer1(x)
        x = F.relu(x)
        x = self.dropout(x)
        x = self.layer2(x)

        return x

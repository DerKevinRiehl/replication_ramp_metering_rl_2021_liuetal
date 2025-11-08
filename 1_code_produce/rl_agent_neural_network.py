# #############################################################################
# Neural network architecture of Neural Network.
# #############################################################################




############## IMPORTS
import torch.nn as nn
import torch.nn.functional as F




############## NEURAL NETWORK ARCHITECTURE
class ForkedCNN(nn.Module):
    def __init__(self):
        super(ForkedCNN, self).__init__()
        # Shared convolutional layers
        self.conv1 = nn.Conv2d(in_channels=3, out_channels=32, kernel_size=(1,8), stride=(1,4))
        self.conv2 = nn.Conv2d(in_channels=32, out_channels=64, kernel_size=(1,4), stride=(1,2))
        self.conv3 = nn.Conv2d(in_channels=64, out_channels=64, kernel_size=(1,3), stride=(1,1))
        # Output branch 1
        self.fc1_branch1 = nn.Linear(64 * 4 * 60, 256)  # 15360
        self.output1 = nn.Linear(256, 2)
        # Output branch 2
        self.fc1_branch2 = nn.Linear(64 * 4 * 60, 256)
        self.output2 = nn.Linear(256, 2)

    def forward(self, x):
        # Pass through shared CNN layers
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        # Flatten the tensor for the fully connected layers
        x = x.view(x.size(0), -1)
        # Branch 1
        b1 = F.relu(x)
        b1 = F.relu(self.fc1_branch1(b1))
        out1 = self.output1(b1)
        # Branch 2
        b2 = F.relu(x)
        b2 = F.relu(self.fc1_branch2(b2))
        out2 = self.output2(b2)
        return out1, out2
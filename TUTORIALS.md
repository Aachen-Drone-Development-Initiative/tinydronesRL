
## Installing Pufferlib on the RWTH Cluster (CLAIX-25)

To start, ssh into `login25-g-1.hpc.itc.rwth-aachen.de` which is the only login node with GPUs on claix-25.
For example something like this, where `ab123456` is the user name

    ssh ab123456@login25-g-1.hpc.itc.rwth-aachen.de
    
You will want to create an alias for this address such that you can just do `ssh my_alias`.
You will also want to create an ssh key for you'r rwth hpc account, so that you wont't have to use 2FA for every login.
Ask your favorite LLM how to do both of these.

#### Loading the modules

Before installing anthing we should load the modules, such that everything depends on the same modules.

Load CUDA module:

    module purge
    module load GCCcore/14.3.0 NCCL/2.27.7-CUDA-13.1.0

#### Installing ccache (dependency of pufferlib).

We install it into the `~/.local/bin` folder

    git clone https://github.com/ccache/ccache.git
    cd ccache
    mkdir build
    cd build
    cmake -D CMAKE_BUILD_TYPE=Release -D CMAKE_INSTALL_PREFIX=~/.local ..
    make -j
    make install
    
To make `ccache` findable from your shell, you need to add the `~/.local/bin` folder to your PATH. Simply put this in the `~/.zshrc` file:

    export PATH="${PATH}:$HOME/.local/bin"
    
Then source the `~/.zshrc` file to reload it manually:
    
    `source ~/.zshrc`
    
#### Getting Pufferlib

You have to get my fork, because default pufferlib doesn't work with the `libgomp` on the cluster.
    
    cd
    git clone https://github.com/yuzeni/PufferLib.git --depth=1
    
## Training with Pufferlib on the cluster
    
Building and training the drone example:

    cd PufferLib
    ./build.sh drone
    ./puffer train
    
## Local evaluation

Synchonize the checkpoints (trained models) between the cluster and your local pufferlib:  
Replace `cluster` with your actual ssh alias or `username@login23-g-1.hpc.itc.rwth-aachen.de`.  

    cd pufferlib
    rsync -avP cluster:~/PufferLib/checkpoints/ ./checkpoints/
    
Compile and run the drone environment locally, using the latest checkpoint.

    ./build.sh drone --cpu
    ./drone eval latest

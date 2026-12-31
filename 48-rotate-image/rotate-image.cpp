class Solution {
public:
    void rotate(vector<vector<int>>& matrix) {
        int n = matrix.size(); // square matrix

        //****Cyclic Approach****//
        // for (int r=0; r<n/2; r++)
        // {
        //     // for (int c=r; c<n-r-1; c++)
        //     // {
                
        //     //     //Currently at 1st corner of a sqaure
        //     //     for (int i=1; i<4; i++)
        //     //     {
        //     //         switch(i)
        //     //         {
        //     //             case 1: //Places 4th corner element at correct place
        //     //             {
        //     //                 swap(matrix[r][c],matrix[n-1-c][r]);
        //     //                 break;
        //     //             }
        //     //             case 2: //Places 3rd corner element at correct place
        //     //             {
        //     //                 swap(matrix[n-1-c][r],matrix[n-1-r][n-1-c]);
        //     //                 break;
        //     //             }
        //     //             case 3: //Places 2nd and 1st corner element at correct places.
        //     //             {
        //     //                 swap(matrix[n-1-r][n-1-c],matrix[c][n-1-r]);
        //     //                 break;
        //     //             }
        //     //         }
        //     //     }
        //     // }
        // }    

        //****Transpose Approach****//
        for (int r=0; r<n-1; r++)
        {
            for (int c=r; c<n; c++)
            {
                swap(matrix[r][c], matrix[c][r]);
            }    
        }

        for (int r=0; r<n; r++)
        {
            reverse(matrix[r].begin(), matrix[r].end());
        }
    }
};